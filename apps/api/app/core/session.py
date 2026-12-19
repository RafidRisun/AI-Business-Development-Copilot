import hashlib
import json
from secrets import compare_digest
from typing import Annotated

import psycopg
from fastapi import Depends, Header, Request, Response
from psycopg.rows import dict_row
from psycopg.types.json import Jsonb

from app.core.settings import settings


class Problem(Exception):
    def __init__(self, status: int, code: str, message: str):
        self.status, self.code, self.message = status, code, message


def connect():
    return psycopg.connect(
        settings.database_url.get_secret_value(),
        row_factory=dict_row,
        connect_timeout=3,
    )


def session(request: Request):
    credential = "Bearer " + settings.operator_token.get_secret_value()
    if not compare_digest(
        request.headers.get("authorization", "").encode(), credential.encode()
    ):
        raise Problem(401, "unauthorized", "Operator credential required.")
    with connect() as db:
        db.execute("SELECT set_config('app.org', %s, true)", (str(settings.org_id),))
        operator = db.execute(
            "SELECT active,can_review FROM operators WHERE org_id=%s AND id=%s",
            (settings.org_id, settings.operator_id),
        ).fetchone()
        if not operator or not operator["active"]:
            raise Problem(403, "inactive", "Operator unavailable.")
        request.state.can_review = operator["can_review"]
        yield db


DB = Annotated[psycopg.Connection, Depends(session, scope="function")]
Key = Annotated[
    str,
    Header(
        alias="Idempotency-Key",
        min_length=1,
        max_length=128,
        pattern=r"^[A-Za-z0-9._:-]+$",
    ),
]
Version = Annotated[int, Header(alias="If-Match", ge=0)]


def check_version(expected, current):
    if expected != current:
        raise Problem(412, "stale", "This record changed. Refresh and retry.")


def mutate(db, request: Request, response: Response, key: str, operation, fresh=None):
    """Reserve before writing. Identical concurrent requests wait on the unique key."""
    scope = (settings.org_id, settings.operator_id, request.url.path, key)
    digest = hashlib.sha256(request.state.payload).hexdigest()
    receipt = db.execute(
        """INSERT INTO receipts(org_id,actor_id,route,key,digest)
        VALUES(%s,%s,%s,%s,%s) ON CONFLICT DO NOTHING RETURNING id""",
        (*scope, digest),
    ).fetchone()
    if not receipt:
        prior = db.execute(
            """SELECT digest,result,status FROM receipts
          WHERE org_id=%s AND actor_id=%s AND route=%s AND key=%s""",
            scope,
        ).fetchone()
        if prior["digest"] != digest:
            raise Problem(409, "key_conflict", "Use a new key for changed input.")
        if fresh is not None:
            fresh(prior["result"])
        response.status_code = prior["status"]
        return json.dumps(prior["result"])
    status, resource = operation()
    db.execute(
        "UPDATE receipts SET resource_id=%s,status=%s,result=%s WHERE id=%s",
        (resource.id, status, Jsonb(resource.model_dump(mode="json")), receipt["id"]),
    )
    response.status_code = status
    return resource.model_dump_json()


async def capture_payload(request: Request):
    if request.method in {"POST", "PUT", "PATCH"}:
        request.state.payload = (
            request.headers.get("if-match", "").encode() + b":" + await request.body()
        )

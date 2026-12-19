import json
from datetime import UTC, datetime
from typing import Annotated, Literal
from uuid import UUID

from fastapi import APIRouter, Depends, Request, Response
from pydantic import ConfigDict, Field

from app import index
from app.core.evidence import (
    check_reviewer,
    invalid,
    normalized,
    record,
    reviewer,
    scope,
)
from app.core.session import (
    DB,
    Key,
    Problem,
    Version,
    capture_payload,
    check_version,
    mutate,
)
from app.core.settings import settings
from app.portfolio.chunks import chunks
from app.portfolio.store import Kind, Revision, approved, read
from app.prospects.schemas import Contract, Label, Labels

router = APIRouter(prefix="/v1/portfolio", dependencies=[Depends(capture_payload)])


class Upload(Contract):
    model_config = ConfigDict(str_strip_whitespace=False)
    reference: Label
    publisher: Label
    title: Label
    kind: Kind
    text: str = Field(min_length=1, max_length=1048576)


class Approval(Contract):
    action: Literal["approve"]
    spans: list[Annotated[int, Field(ge=0)]] = Field(min_length=1, max_length=1000)
    use_cases: Labels
    region: Labels
    domain: Labels = Field(default_factory=list)
    tech_stack: Labels = Field(default_factory=list)
    expires_at: str | None = Field(None, max_length=40)


class Revocation(Contract):
    action: Literal["revoke"]
    reason: Label


@router.get("")
def portfolio(db: DB) -> list[Revision]:
    return [
        read(db, row["source_id"])
        for row in db.execute(
            "SELECT source_id FROM editions ORDER BY created_at DESC"
        ).fetchall()
    ]


@router.get("/{source}")
def inspect(source: UUID, db: DB) -> Revision:
    return read(db, source)


def lock_catalog(db):
    db.execute(
        "SELECT org_id FROM organizations WHERE org_id=%s FOR UPDATE",
        (settings.org_id,),
    )


def changed(db):
    db.execute(
        "UPDATE organizations SET catalog_version=catalog_version+1 WHERE org_id=%s",
        (settings.org_id,),
    )


@router.post("", status_code=201, responses={200: {"model": Revision}})
def upload(
    body: Upload, key: Key, db: DB, request: Request, response: Response
) -> Revision:
    def create():
        text = body.text.replace("\r\n", "\n").replace("\r", "\n")
        if (
            len(body.text.encode()) > 1048576
            or any(ord(c) < 32 and c not in "\n\t" for c in text)
            or not body.reference.lower().endswith((".md", ".txt"))
            or not all(s.strip() for s in (body.title, body.publisher, body.reference))
        ):
            raise invalid()
        lock_catalog(db)
        db.execute(
            """INSERT INTO items(org_id,actor_id,reference,publisher,title,kind)
            VALUES(%s,%s,%s,%s,%s,%s) ON CONFLICT DO NOTHING""",
            (*scope(), body.reference, body.publisher, body.title, body.kind),
        )
        item = db.execute(
            "SELECT * FROM items WHERE reference=%s", (body.reference,)
        ).fetchone()
        if any(item[k] != getattr(body, k) for k in ("publisher", "kind", "title")):
            raise Problem(
                409,
                "owner_conflict",
                "Use the existing seller, title and kind for this reference.",
            )
        checksum = index.digest(text)
        prior = db.execute(
            "SELECT id FROM sources WHERE item_id=%s AND digest=%s",
            (item["id"], checksum),
        ).fetchone()
        if prior:
            return 200, read(db, prior["id"])
        source = db.execute(
            """INSERT INTO sources(org_id,actor_id,item_id,reference,publisher,content,digest,revision)
            SELECT %s,%s,%s,%s,%s,%s,%s,count(*)+1 FROM sources WHERE item_id=%s RETURNING id""",
            (
                *scope(),
                item["id"],
                body.reference,
                body.publisher,
                text,
                checksum,
                item["id"],
            ),
        ).fetchone()["id"]
        db.execute(
            "INSERT INTO editions(org_id,actor_id,item_id,source_id) VALUES(%s,%s,%s,%s)",
            (*scope(), item["id"], source),
        )
        with db.cursor() as cur:
            cur.executemany(
                """INSERT INTO chunks(org_id,actor_id,source_id,ordinal,section,start_pos,end_pos,digest,oversized)
                VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s)""",
                [(*scope(), source, *span) for span in chunks(text)],
            )
        return 201, read(db, source)

    def fresh(saved):
        check_version(saved["version"], read(db, UUID(saved["id"])).version)

    return Revision.model_validate_json(
        mutate(db, request, response, key, create, fresh)
    )


def approve(db, rev, body):
    selected = set(body.spans)
    tags, regions, domains, tech = [
        normalized(v)
        for v in (body.use_cases, body.region, body.domain, body.tech_stack)
    ]
    if (
        rev.state != "pending"
        or len(selected) != len(body.spans)
        or max(selected) >= len(rev.chunks)
        or not tags
        or not regions
        or len(tags) != len(body.use_cases)
    ):
        raise invalid()
    expiry = None
    if body.expires_at is not None:
        try:
            expiry = datetime.fromisoformat(body.expires_at)
        except ValueError:
            raise invalid() from None
        if not expiry.tzinfo or expiry <= datetime.now(UTC):
            raise invalid()
    for chunk in rev.chunks:
        external = chunk.ordinal in selected
        if external and chunk.oversized:
            raise invalid()
        db.execute(
            """INSERT INTO proofs(org_id,actor_id,chunk_id,wording,use_cases,region,domain,tech_stack,permission,expires_at)
            VALUES(%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)""",
            (
                *scope(),
                chunk.id,
                chunk.excerpt,
                tags,
                regions,
                domains,
                tech,
                "external" if external else "internal",
                expiry,
            ),
        )
    retired = db.execute(
        """UPDATE editions SET state='superseded',version=version+1,updated_at=now()
        WHERE item_id=(SELECT item_id FROM sources WHERE id=%s) AND state IN ('approved','pending')
        AND source_id IN (SELECT id FROM sources WHERE revision<%s) RETURNING source_id""",
        (rev.id, rev.revision),
    ).fetchall()
    for row in retired:
        record(db, row["source_id"], "supersede", "Replacement approved")


def change(db, source, version, key, request, response, body):
    reviewer(request)
    check_reviewer(db)

    def create():
        lock_catalog(db)
        rev = read(db, source)
        check_version(version, rev.version)
        action = body.action if body else "reindex"
        if isinstance(body, Approval):
            approve(db, rev, body)
        elif rev.state != "approved":
            raise invalid()
        revoke = isinstance(body, Revocation)
        record(
            db,
            source,
            action,
            body.reason
            if revoke
            else "External spans confirmed"
            if body
            else "Index retry",
        )
        db.execute(
            """UPDATE editions SET state=%s,index_state='pending',version=version+1,updated_at=now()
            WHERE source_id=%s""",
            ("revoked" if revoke else "approved", source),
        )
        changed(db)
        return 200, read(db, source)

    saved = json.loads(mutate(db, request, response, key, create))
    latest = read(db, source)
    check_version(saved["version"], latest.version)
    if latest.state != "approved" or latest.index_state != "pending":
        return latest

    # Publish the pending switch and receipt before calling the external index.
    # A crash leaves no usable predecessor and a resumable pending revision.
    rows = approved(db, source)
    db.commit()
    try:
        index.index_revision(rows)
        state = "ready"
    except Problem:
        state = "failed"
    request.state.index_state = state
    db.execute("SELECT set_config('app.org',%s,true)", (str(settings.org_id),))
    lock_catalog(db)
    db.execute(
        """UPDATE editions SET index_state=%s,updated_at=now()
        WHERE source_id=%s AND version=%s AND state='approved' AND index_state='pending'""",
        (state, source, latest.version),
    )
    result = read(db, source)
    check_version(latest.version, result.version)
    return result


@router.post("/{source}/decision")
def decide(
    source: UUID,
    body: Annotated[Approval | Revocation, Field(discriminator="action")],
    version: Version,
    key: Key,
    db: DB,
    request: Request,
    response: Response,
) -> Revision:
    return change(db, source, version, key, request, response, body)


@router.post("/{source}/reindex")
def retry(
    source: UUID,
    body: Contract,
    version: Version,
    key: Key,
    db: DB,
    request: Request,
    response: Response,
) -> Revision:
    return change(db, source, version, key, request, response, None)

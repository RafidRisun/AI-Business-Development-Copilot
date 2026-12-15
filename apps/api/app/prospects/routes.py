from datetime import datetime
from uuid import UUID

from fastapi import APIRouter, Depends, Request, Response
from psycopg.types.json import Jsonb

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
from app.prospects.schemas import Contract, Profile, Target, Website
from app.reviews.ledger import Review, review_without_evidence

router = APIRouter(prefix="/v1", dependencies=[Depends(capture_payload)])
ORG, ACTOR = settings.org_id, settings.operator_id


class Account(Contract):
    id: UUID
    host: str
    version: int
    created_at: datetime
    review: Review | None
    stale: bool


@router.get("/target")
def target(db: DB) -> Target:
    row = db.execute(
        """SELECT id,version,regions,industries,service,buyer_role,use_cases,
        required_domains,required_technologies,rubric,weights
        FROM targets WHERE org_id=%s ORDER BY version DESC LIMIT 1""",
        (ORG,),
    ).fetchone()
    return Target.model_validate(row)


@router.put("/target", status_code=201)
def save_target(
    profile: Profile,
    version: Version,
    key: Key,
    db: DB,
    request: Request,
    response: Response,
) -> Target:
    def create():
        db.execute(
            "SELECT org_id FROM organizations WHERE org_id=%s FOR UPDATE", (ORG,)
        )
        check_version(version, target(db).version)
        db.execute(
            """INSERT INTO targets(org_id,actor_id,version,regions,industries,service,
            buyer_role,use_cases,required_domains,required_technologies)
            VALUES(%(org)s,%(actor)s,%(version)s,%(regions)s,%(industries)s,%(service)s,
            %(buyer_role)s,%(use_cases)s,%(required_domains)s,%(required_technologies)s)""",
            dict(org=ORG, actor=ACTOR, version=version + 1, **profile.model_dump()),
        )
        return 201, target(db)

    def fresh(saved):
        check_version(saved["version"], target(db).version)

    return Target.model_validate_json(mutate(db, request, response, key, create, fresh))


def accounts(db, account_id=None):
    rows = db.execute(
        """SELECT p.id,p.host,p.version,p.created_at,e.ledger::text AS ledger,
        coalesce(e.target_id<>t.id OR e.evidence_version<>p.evidence_version
                 OR e.catalog_version<>o.catalog_version OR e.first_expiry<=now(),false) AS stale
        FROM prospects p JOIN organizations o USING(org_id)
        CROSS JOIN LATERAL (SELECT id FROM targets WHERE org_id=p.org_id ORDER BY version DESC LIMIT 1) t
        LEFT JOIN LATERAL (SELECT * FROM evaluations WHERE prospect_id=p.id AND org_id=p.org_id
                           ORDER BY created_at DESC LIMIT 1) e ON true
        WHERE p.org_id=%s AND (%s::uuid IS NULL OR p.id=%s)
        ORDER BY p.host""",
        (ORG, account_id, account_id),
    ).fetchall()
    result = []
    for row in rows:
        ledger = row.pop("ledger")
        result.append(
            Account(
                **row, review=Review.model_validate_json(ledger) if ledger else None
            )
        )
    return result


@router.get("/prospects")
def listing(db: DB) -> list[Account]:
    return accounts(db)


@router.get("/prospects/{account_id}")
def detail(account_id: UUID, db: DB) -> Account:
    found = accounts(db, account_id)
    if not found:
        raise Problem(404, "not_found", "Account not found.")
    return found[0]


@router.post("/prospects", status_code=201, responses={200: {"model": Account}})
def add(
    website: Website, key: Key, db: DB, request: Request, response: Response
) -> Account:
    def create():
        host = website.website
        row = db.execute(
            """INSERT INTO prospects(org_id,actor_id,host,display_name)
           VALUES(%s,%s,%s,%s) ON CONFLICT(org_id,host) DO NOTHING RETURNING id""",
            (ORG, ACTOR, host, host),
        ).fetchone()
        if row:
            return 201, detail(row["id"], db)
        existing = db.execute(
            "SELECT id FROM prospects WHERE org_id=%s AND host=%s", (ORG, host)
        ).fetchone()
        return 200, detail(existing["id"], db)

    def fresh(saved):
        current = detail(UUID(saved["id"]), db)
        check_version(saved["version"], current.version)
        if saved["review"] and current.stale:
            raise Problem(412, "stale", "Refresh the review.")

    return Account.model_validate_json(
        mutate(db, request, response, key, create, fresh)
    )


@router.post("/prospects/{account_id}/reviews", status_code=201)
def review(
    account_id: UUID,
    body: Contract,
    version: Version,
    key: Key,
    db: DB,
    request: Request,
    response: Response,
) -> Review:
    if not request.state.can_review:
        raise Problem(403, "denied", "Review permission required.")

    def create():
        catalog = db.execute(
            "SELECT catalog_version FROM organizations WHERE org_id=%s FOR SHARE",
            (ORG,),
        ).fetchone()
        account = db.execute(
            "SELECT * FROM prospects WHERE org_id=%s AND id=%s FOR UPDATE",
            (ORG, account_id),
        ).fetchone()
        if not account:
            raise Problem(404, "not_found", "Account not found.")
        check_version(version, account["version"])
        result = review_without_evidence(target(db), account["evidence_version"])
        db.execute(
            """INSERT INTO evaluations(org_id,id,actor_id,prospect_id,target_id,evidence_version,
            catalog_version,as_of,ledger) VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s)""",
            (
                ORG,
                result.id,
                ACTOR,
                account_id,
                result.target_id,
                account["evidence_version"],
                catalog["catalog_version"],
                result.reviewed_at.date(),
                Jsonb(result.model_dump(mode="json")),
            ),
        )
        return 201, result

    def fresh(saved):
        current = detail(account_id, db)
        check_version(version, current.version)
        if current.stale or str(target(db).id) != saved["target_id"]:
            raise Problem(412, "stale", "Refresh the review.")

    result = Review.model_validate_json(
        mutate(db, request, response, key, create, fresh)
    )
    request.state.gaps = result.gaps
    return result

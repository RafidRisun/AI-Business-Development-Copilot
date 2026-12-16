from datetime import datetime
from uuid import UUID

from fastapi import APIRouter, Depends, Request, Response
from psycopg.types.json import Jsonb
from pydantic import TypeAdapter

from app.ai.retrieval import Search, recheck, search
from app.core.evidence import check_reviewer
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
review_type = TypeAdapter(Review | Search)


class Account(Contract):
    id: UUID
    host: str
    version: int
    created_at: datetime
    review: Review | Search | None
    stale: bool


@router.get("/target")
def target(db: DB) -> Target:
    row = db.execute(
        """SELECT id,version,regions,industries,service,buyer_role,use_cases,
        required_domains,required_technologies,rubric,weights
        FROM targets WHERE org_id=%s ORDER BY version DESC LIMIT 1""",
        (settings.org_id,),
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
            "SELECT org_id FROM organizations WHERE org_id=%s FOR UPDATE",
            (settings.org_id,),
        )
        check_version(version, target(db).version)
        db.execute(
            """INSERT INTO targets(org_id,actor_id,version,regions,industries,service,
            buyer_role,use_cases,required_domains,required_technologies)
            VALUES(%(org)s,%(actor)s,%(version)s,%(regions)s,%(industries)s,%(service)s,
            %(buyer_role)s,%(use_cases)s,%(required_domains)s,%(required_technologies)s)""",
            dict(
                org=settings.org_id,
                actor=settings.operator_id,
                version=version + 1,
                **profile.model_dump(),
            ),
        )
        return 201, target(db)

    def fresh(saved):
        check_version(saved["version"], target(db).version)

    return Target.model_validate_json(mutate(db, request, response, key, create, fresh))


def accounts(db, account_id=None):
    rows = db.execute(
        """SELECT p.id,p.host,p.version,p.created_at,e.ledger::text AS ledger,
        coalesce(e.target_id<>t.id OR e.evidence_version<>p.evidence_version
                 OR e.created_at<=p.search_failed_at OR p.suppressed
                 OR e.catalog_version<>o.catalog_version OR e.first_expiry<=now(),false) AS stale
        FROM prospects p JOIN organizations o USING(org_id)
        CROSS JOIN LATERAL (SELECT id FROM targets WHERE org_id=p.org_id ORDER BY version DESC LIMIT 1) t
        LEFT JOIN LATERAL (
            SELECT target_id,evidence_version,catalog_version,first_expiry,ledger,created_at FROM evaluations WHERE prospect_id=p.id AND org_id=p.org_id
            UNION ALL
            SELECT target_id,evidence_version,catalog_version,first_expiry,result,created_at FROM searches WHERE prospect_id=p.id AND org_id=p.org_id
                           ORDER BY created_at DESC LIMIT 1) e ON true
        WHERE p.org_id=%s AND (%s::uuid IS NULL OR p.id=%s)
        ORDER BY p.host""",
        (settings.org_id, account_id, account_id),
    ).fetchall()
    result = []
    for row in rows:
        ledger = row.pop("ledger")
        review = None
        if ledger:
            review = review_type.validate_json(ledger)
            if row["stale"] and isinstance(review, Search):
                review.matches = []
        result.append(Account(**row, review=review))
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
            (settings.org_id, settings.operator_id, host, host),
        ).fetchone()
        if row:
            return 201, detail(row["id"], db)
        existing = db.execute(
            "SELECT id FROM prospects WHERE org_id=%s AND host=%s",
            (settings.org_id, host),
        ).fetchone()
        return 200, detail(existing["id"], db)

    def fresh(saved):
        current = detail(UUID(saved["id"]), db)
        check_version(saved["version"], current.version)
        if saved["review"] and (
            current.stale
            or not current.review
            or str(current.review.id) != saved["review"]["id"]
        ):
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
) -> Review | Search:
    if not request.state.can_review:
        raise Problem(403, "denied", "Review permission required.")

    def create():
        catalog = db.execute(
            "SELECT catalog_version FROM organizations WHERE org_id=%s",
            (settings.org_id,),
        ).fetchone()
        account = db.execute(
            "SELECT * FROM prospects WHERE org_id=%s AND id=%s",
            (settings.org_id, account_id),
        ).fetchone()
        if not account:
            raise Problem(404, "not_found", "Account not found.")
        check_version(version, account["version"])
        profile = target(db)
        retrieval = None
        if account["evidence_version"]:
            retrieval = search(db, account, profile)
        check_reviewer(db)
        current = db.execute(
            "SELECT catalog_version FROM organizations WHERE org_id=%s FOR SHARE",
            (settings.org_id,),
        ).fetchone()
        locked = db.execute(
            "SELECT version,suppressed FROM prospects WHERE id=%s FOR UPDATE",
            (account_id,),
        ).fetchone()
        check_version(version, locked["version"])
        check_version(catalog, current)
        check_version(profile.id, target(db).id)
        if locked["suppressed"]:
            raise Problem(409, "suppressed", "Account is suppressed.")
        if retrieval:
            result, expiry = retrieval
            recheck(db, result, account, profile)
            db.execute(
                """INSERT INTO searches(org_id,id,actor_id,prospect_id,target_id,evidence_version,
                catalog_version,first_expiry,result) VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s)""",
                (
                    settings.org_id,
                    result.id,
                    settings.operator_id,
                    account_id,
                    profile.id,
                    account["evidence_version"],
                    current["catalog_version"],
                    expiry,
                    Jsonb(result.model_dump(mode="json")),
                ),
            )
            return 201, result
        result = review_without_evidence(profile, account["evidence_version"])
        db.execute(
            """INSERT INTO evaluations(org_id,id,actor_id,prospect_id,target_id,evidence_version,
            catalog_version,as_of,ledger) VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s)""",
            (
                settings.org_id,
                result.id,
                settings.operator_id,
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
        if (
            current.stale
            or not current.review
            or str(current.review.id) != saved["id"]
            or str(target(db).id) != saved["target_id"]
        ):
            raise Problem(412, "stale", "Refresh the review.")

    try:
        result = review_type.validate_json(
            mutate(db, request, response, key, create, fresh)
        )
    except Problem as exc:
        if exc.code == "index_unavailable":
            # Roll back the unfinished idempotency receipt. Retain only the failure time.
            db.rollback()
            db.execute("SELECT set_config('app.org',%s,true)", (str(settings.org_id),))
            db.execute(
                "UPDATE prospects SET search_failed_at=clock_timestamp() WHERE id=%s AND version=%s",
                (account_id, version),
            )
            db.commit()
        raise
    request.state.retrieval = result.retrieval
    request.state.count = len(result.matches)
    request.state.gaps = result.gaps
    return result

from datetime import UTC, datetime

from fastapi import APIRouter
from starlette.concurrency import run_in_threadpool

from app.core.evidence import check_reviewer, normalized
from app.core.session import DB, check_version
from app.core.settings import settings
from app.discover.feeds import Source, load
from app.discover.match import DiscoveryItem, match, public_query, terms
from app.portfolio.store import approved
from app.prospects.routes import target
from app.prospects.schemas import Contract, Target

router = APIRouter(prefix="/v1")


class SourceStatus(Contract):
    name: Source
    unavailable: bool
    checked: datetime
    count: int


class Discovery(Contract):
    target: Target
    portfolio_count: int
    tag_mismatch: bool
    sources: list[SourceStatus]
    items: list[DiscoveryItem]


def catalog(db):
    check_reviewer(db)
    profile = target(db)
    markets = set(normalized([*profile.regions, "global"]))
    domains = set(normalized(profile.required_domains))
    tech = set(normalized(profile.required_technologies))
    # Discovery compares wording, not proof of fit. Only approved seller material
    # within the target's permitted markets, domains and stack can influence order.
    proofs = [
        row
        for row in approved(db)
        if row["index_state"] == "ready"
        and (not profile.regions or markets.intersection(row["region"]))
        and (not domains or domains.intersection(row["domain"]))
        and tech.issubset(row["tech_stack"])
        and row["approved"] <= datetime.now(UTC)
    ]
    return profile, proofs


def finish(db, profile, feeds, everywhere):
    db.execute("SELECT set_config('app.org',%s,true)", (str(settings.org_id),))
    current, proofs = catalog(db)
    check_version(profile.id, current.id)
    prospects = {
        row["host"]: None if row["suppressed"] else row["id"]
        for row in db.execute(
            "SELECT id,host,suppressed FROM prospects WHERE org_id=%s",
            (settings.org_id,),
        )
    }
    now = datetime.now(UTC)
    tags = set(normalized(current.use_cases))
    return Discovery(
        target=current,
        portfolio_count=len(proofs),
        tag_mismatch=bool(
            tags
            and proofs
            and not any(tags.intersection(row["use_cases"]) for row in proofs)
        ),
        sources=[
            SourceStatus(
                name=f.source,
                checked=f.checked,
                unavailable=f.unavailable,
                count=len(f.rows),
            )
            for f in feeds
        ],
        items=match(feeds, current, proofs, prospects, now, everywhere),
    )


@router.get("/discover")
async def discover(db: DB, everywhere: bool = False) -> Discovery:
    profile, proofs = await run_in_threadpool(catalog, db)
    if not proofs and not terms(
        profile.service,
        profile.buyer_role,
        *profile.use_cases,
        *profile.industries,
        *profile.required_domains,
        *profile.required_technologies,
    ):
        return Discovery(
            target=profile, portfolio_count=0, tag_mismatch=False, sources=[], items=[]
        )
    # Release the read transaction before networking. Reauthorize and reread
    # current permissions, revisions and opt-outs even for a public cache hit.
    query = public_query(profile, proofs, everywhere)
    await run_in_threadpool(db.commit)
    feeds = await load(query)
    return await run_in_threadpool(finish, db, profile, feeds, everywhere)

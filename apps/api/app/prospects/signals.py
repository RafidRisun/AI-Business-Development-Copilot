from datetime import UTC, date, datetime, timedelta
from typing import Literal
from urllib.parse import urlsplit
from uuid import UUID

from fastapi import APIRouter, Depends, Request, Response
from psycopg.types.json import Jsonb
from pydantic import Field

from app.core.evidence import (
    Day,
    check_reviewer,
    invalid,
    normalized,
    record,
    require,
    reviewer,
    scope,
)
from app.core.session import DB, Key, Version, capture_payload, check_version, mutate
from app.index import digest
from app.prospects.schemas import Contract, Label, Labels, Website

router = APIRouter(prefix="/v1", dependencies=[Depends(capture_payload)])


class Passage(Contract):
    kind: Literal["need", "event", "profile", "route"]
    publisher: Label
    url: str = Field(min_length=1, max_length=2048)
    excerpt: str = Field(min_length=1, max_length=4000)
    published_on: Day | None = None
    use_cases: Labels = Field(default_factory=list)
    conflict_group: Label | None = None
    industry: Label | None = None
    region: Label | None = None
    buyer_role: Label | None = None
    function: Label | None = None


class Signal(Passage):
    id: UUID
    source_id: UUID
    prospect_id: UUID
    version: int
    state: Literal["pending", "verified", "disputed", "revoked"]
    captured_at: datetime
    reviewed_at: datetime | None
    checksum: str


class Decision(Contract):
    action: Literal["verify", "dispute", "revoke"]
    reason: Label


def subject(db, account_id):
    return require(
        db.execute(
            "SELECT * FROM prospects WHERE id=%s FOR UPDATE", (account_id,)
        ).fetchone()
    )


def signals(db, account_id):
    rows = db.execute(
        """SELECT g.id,g.source_id,g.prospect_id,g.kind,g.version,g.use_cases,g.conflict_group,
        g.attributes,g.state,g.reviewed_at,s.content AS excerpt,s.publisher,s.reference AS url,
        s.created_at AS captured_at,s.published_on,s.digest AS checksum
        FROM signals g JOIN sources s ON (s.org_id,s.prospect_id,s.id)=(g.org_id,g.prospect_id,g.source_id)
        WHERE g.prospect_id=%s ORDER BY g.created_at DESC""",
        (account_id,),
    ).fetchall()
    result = []
    for row in rows:
        if row["published_on"]:
            row["published_on"] = row["published_on"].isoformat()
        row.update(row.pop("attributes"))
        result.append(Signal(**row))
    return result


def conflicts(facts):
    return {
        s.conflict_group for s in facts if s.conflict_group and s.state == "disputed"
    }


def assess(signal, target, now, disputed):
    """Return an exclusion or an exclusive UTC expiry for this proposition."""
    if signal.state in ("disputed", "revoked"):
        return signal.state, None
    if signal.conflict_group in disputed:
        return "disputed", None
    if (
        signal.state != "verified"
        or not signal.reviewed_at
        or signal.checksum != digest(signal.excerpt)
    ):
        return "unverified", None
    dates = [signal.reviewed_at.date()]
    if signal.kind == "event":
        if not signal.published_on:
            return "undated", None
        dates.append(date.fromisoformat(signal.published_on))
    if signal.reviewed_at > now or max(dates) > now.date():
        return "future", None
    if (now.date() - min(dates)).days > 90:
        return "stale", None
    if signal.kind == "profile":
        matches = (
            signal.region
            and signal.industry
            and normalized([signal.region])[0] in normalized(target.regions)
            and normalized([signal.industry])[0] in normalized(target.industries)
        )
    elif signal.kind == "route":
        path = urlsplit(signal.url).path.strip("/").casefold()
        matches = (
            path
            and path not in {"home", "index.html", "index.php"}
            and signal.function
            and target.buyer_role
            and signal.buyer_role
            and target.buyer_role.casefold() == signal.buyer_role.casefold()
        )
    else:
        matches = set(signal.use_cases).intersection(normalized(target.use_cases))
    if not matches:
        return "incompatible", None
    return None, datetime.combine(
        min(dates) + timedelta(days=91), datetime.min.time(), UTC
    )


def eligible(db, account_id, target, now):
    facts = signals(db, account_id)
    disputed = conflicts(facts)
    for signal in facts:
        if signal.kind in ("event", "need"):
            reason, expiry = assess(signal, target, now, disputed)
            if not reason:
                tags = sorted(
                    set(signal.use_cases).intersection(normalized(target.use_cases))
                )
                yield signal, tags, expiry


def one(db, signal_id):
    row = require(
        db.execute(
            "SELECT prospect_id FROM signals WHERE id=%s", (signal_id,)
        ).fetchone()
    )
    return next(s for s in signals(db, row["prospect_id"]) if s.id == signal_id)


def save(db, key, request, response, operation):
    def fresh(saved):
        check_version(saved["version"], one(db, UUID(saved["id"])).version)

    return Signal.model_validate_json(
        mutate(db, request, response, key, operation, fresh)
    )


@router.get("/prospects/{account_id}/signals")
def listing(account_id: UUID, db: DB) -> list[Signal]:
    require(
        db.execute("SELECT id FROM prospects WHERE id=%s", (account_id,)).fetchone()
    )
    return signals(db, account_id)


def source_host(url):
    try:
        if urlsplit(url).scheme in ("http", "https"):
            return Website(website=url).website
    except ValueError:
        pass
    raise invalid()


@router.post(
    "/prospects/{account_id}/signals",
    status_code=201,
    responses={200: {"model": Signal}},
)
def capture(
    account_id: UUID,
    body: Passage,
    version: Version,
    key: Key,
    db: DB,
    request: Request,
    response: Response,
) -> Signal:
    def create():
        account = subject(db, account_id)
        check_version(version, account["version"])
        source_host(body.url)
        excerpt = body.excerpt.replace("\r\n", "\n").replace("\r", "\n")
        tags = normalized(body.use_cases)
        if (
            len(excerpt.split()) > 100
            or "\x00" in excerpt
            or len(tags) != len(body.use_cases)
            or body.kind in ("event", "need")
            and not tags
            or body.kind == "profile"
            and not (body.industry and body.region)
            or body.kind == "route"
            and not (body.buyer_role and body.function)
        ):
            raise invalid()
        checksum = digest(excerpt)
        for s in signals(db, account_id):
            if s.url == body.url and s.checksum == checksum:
                return 200, s
        source = db.execute(
            """INSERT INTO sources(org_id,actor_id,prospect_id,reference,publisher,content,digest,published_on,revision)
            SELECT %s,%s,%s,%s,%s,%s,%s,%s,count(*)+1 FROM sources WHERE prospect_id=%s AND reference=%s RETURNING id""",
            (
                *scope(),
                account_id,
                body.url,
                body.publisher,
                excerpt,
                checksum,
                body.published_on,
                account_id,
                body.url,
            ),
        ).fetchone()
        attrs = body.model_dump(
            include={"region", "industry", "buyer_role", "function"}
        )
        signal = db.execute(
            """INSERT INTO signals(org_id,actor_id,prospect_id,source_id,kind,use_cases,attributes,conflict_group)
            VALUES(%s,%s,%s,%s,%s,%s,%s,%s) RETURNING id""",
            (
                *scope(),
                account_id,
                source["id"],
                body.kind,
                tags,
                Jsonb(attrs),
                body.conflict_group,
            ),
        ).fetchone()
        return 201, one(db, signal["id"])

    return save(db, key, request, response, create)


@router.post("/signals/{signal_id}/decision")
def decide(
    signal_id: UUID,
    body: Decision,
    version: Version,
    key: Key,
    db: DB,
    request: Request,
    response: Response,
) -> Signal:
    reviewer(request)
    check_reviewer(db)

    def create():
        account = subject(db, one(db, signal_id).prospect_id)
        signal = one(db, signal_id)
        check_version(version, signal.version)
        state = {"verify": "verified", "dispute": "disputed", "revoke": "revoked"}[
            body.action
        ]
        if signal.state in ("revoked", state):
            raise invalid()
        if state == "verified" and (
            source_host(signal.url) != account["host"]
            or signal.published_on
            and signal.published_on > datetime.now(UTC).date().isoformat()
        ):
            raise invalid()
        db.execute(
            """UPDATE signals SET state=%s,reviewed_at=now(),reviewer=%s,
            updated_at=now(),version=version+1 WHERE id=%s""",
            (state, scope()[1], signal_id),
        )
        db.execute(
            """UPDATE prospects SET evidence_version=evidence_version+1,
            version=version+1,updated_at=now() WHERE id=%s""",
            (account["id"],),
        )
        record(db, signal.source_id, body.action, body.reason)
        return 200, one(db, signal_id)

    return save(db, key, request, response, create)

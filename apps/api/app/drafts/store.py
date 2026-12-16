"""Use one prospect lock to serialize writes and revalidate the immutable review."""

from dataclasses import dataclass
from datetime import UTC, datetime
from uuid import uuid4

from psycopg.types.json import Jsonb

from app.ai import follow_up
from app.ai.context import encode
from app.ai.outreach import compose, select_pair
from app.ai.retrieval import recheck
from app.core.evidence import require, scope
from app.core.session import Problem, check_version
from app.core.settings import settings
from app.crm.rules import History, follow_reason, history
from app.drafts.schemas import Draft
from app.index import digest
from app.prospects.routes import detail, target
from app.prospects.signals import assess, conflicts, signals
from app.reviews.ledger import Review


@dataclass
class State:
    account: dict
    review: Review | None
    role: str | None
    reason: str | None
    latest: Draft | None
    crm: History | None
    follow: Draft | None
    stale: bool

    def head(self, purpose):
        return self.follow if purpose == "follow_up" else self.latest

    def current(self, draft):
        if not draft or self.reason:
            return False
        if draft.purpose == "follow_up":
            return (
                self.follow
                and self.follow.id == draft.id
                and not follow_reason(self)
                and draft.evaluation_id == self.review.id
                and draft.opportunity_version == self.crm.row["version"]
                and draft.opportunity_id == self.crm.row["id"]
                and draft.role == self.role
            )
        return (
            not self.reason
            and self.latest
            and self.latest.id == draft.id
            and self.review.id == draft.evaluation_id
            and self.role == draft.role
        )

    def view(self, draft):
        if draft and not self.current(draft):
            return draft.model_copy(
                update={
                    "status": "historical",
                    "reason": self.reason or "superseded",
                    "message": None,
                    "task": None,
                    "selection": None,
                    "follow_up": None,
                    "manifest": [],
                }
            )
        return draft


def read(db, *, prospect=None, draft=None, purpose="initial"):
    row = db.execute(
        """SELECT d.snapshot::text AS snapshot,a.created_at AS approved_at
        FROM drafts d LEFT JOIN draft_approvals a ON (a.org_id,a.draft_id)=(d.org_id,d.id)
        WHERE d.org_id=%s AND ((d.prospect_id=%s AND d.purpose=%s) OR d.id=%s)
        ORDER BY d.revision DESC LIMIT 1""",
        (settings.org_id, prospect, purpose, draft),
    ).fetchone()
    if row:
        result = Draft.model_validate_json(row["snapshot"])
        if row["approved_at"]:
            result.approved_at = row["approved_at"]
            result.status = "approved"
        return result
    if draft:
        raise Problem(404, "not_found", "Draft not found.")


def load(db, prospect, *, write=False):
    db.execute(
        "SELECT org_id FROM organizations WHERE org_id=%s FOR SHARE", (settings.org_id,)
    )
    lock = "FOR UPDATE" if write else "FOR SHARE"
    account = require(
        db.execute(
            f"SELECT * FROM prospects WHERE org_id=%s AND id=%s {lock}",
            (settings.org_id, prospect),
        ).fetchone()
    )
    brief = detail(prospect, db)
    report = brief.review if isinstance(brief.review, Review) else None
    profile = target(db)
    reason = None
    if brief.stale or not report:
        reason = "stale"
    else:
        try:
            check_sources(db, account, report, profile)
        except Problem as exc:
            if exc.status != 412:
                raise
            reason = "stale"
    stale = brief.stale or (report is not None and reason == "stale")
    if not reason:
        if report.conflict:
            reason = "conflict"
        elif set(report.gaps) - {"R"}:
            reason = "missing_evidence"
        elif not profile.buyer_role:
            reason = "missing_role"
        elif not select_pair(report):
            reason = "unmatched_trigger"
    crm = history(db, prospect)
    if account["suppressed"]:
        reason = "suppressed"
    elif crm and crm.block:
        reason = crm.block
    return State(
        account,
        report,
        profile.buyer_role,
        reason,
        read(db, prospect=prospect),
        crm,
        read(db, prospect=prospect, purpose="follow_up"),
        stale,
    )


def check_sources(db, account, review, profile):
    recheck(db, review, account, profile)
    facts = signals(db, account["id"])
    disputed = conflicts(facts)
    by_id = {s.id: s for s in facts}
    now = datetime.now(UTC)
    if review.first_expiry and now >= review.first_expiry:
        raise Problem(412, "stale", "Review expired.")
    for c in review.manifest:
        if c.ref.kind == "signal":
            s = by_id.get(c.ref.id)
            # A verified out-of-market profile supplies filter labels but no point.
            expected = (
                "incompatible"
                if s and s.kind == "profile" and not c.supports and "M" in review.gaps
                else None
            )
            if (
                not s
                or assess(s, profile, now, disputed)[0] != expected
                or (s.source_id, s.version, s.checksum, 0, len(s.excerpt))
                != (c.source_id, c.version, c.checksum, c.start, c.end)
            ):
                raise Problem(412, "stale", "Signal changed.")
    return by_id


def compose_for(state, facts, tone, purpose):
    if purpose == "follow_up":
        return follow_up.compose(state, facts, tone)
    pair = select_pair(state.review)
    return compose(state.review, facts[pair.signal_id], state.role, tone)


def generate(db, state, tone, purpose="initial"):
    report = state.review
    prior = max(
        (d for d in (state.latest, state.follow) if d),
        key=lambda d: d.revision,
        default=None,
    )
    profile = target(db)
    facts = check_sources(db, state.account, report, profile)
    run, selection, email = compose_for(state, facts, tone, purpose)
    follow = purpose == "follow_up"
    if not email:
        raise Problem(409, "refused", "No supported draft.")
    draft = Draft(
        id=uuid4(),
        evaluation_id=report.id,
        role=state.role,
        tone=tone,
        revision=prior.revision + 1 if prior else 1,
        status="preview_only" if report.gaps else "human_review",
        gaps=report.gaps,
        task=run,
        purpose=purpose,
        selection=None if follow else selection,
        follow_up=selection if follow else None,
        opportunity_id=state.crm.row["id"] if follow else None,
        opportunity_version=state.crm.row["version"] if follow else None,
        copy=email,
        rendered_hash=digest(encode(email.model_dump(mode="json"))),
        manifest=[c for c in report.manifest if c.ref.id in run.included],
    )
    check_sources(db, state.account, report, profile)
    db.execute(
        """INSERT INTO drafts(org_id,actor_id,id,prospect_id,evaluation_id,revision,previous_id,rendered_hash,snapshot,
        purpose,opportunity_id,opportunity_version,interaction_id)
        VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)""",
        (
            *scope(),
            draft.id,
            state.account["id"],
            report.id,
            draft.revision,
            prior.id if prior else None,
            draft.rendered_hash,
            Jsonb(draft.model_dump(mode="json")),
            purpose,
            draft.opportunity_id,
            draft.opportunity_version,
            selection.latest.id if follow else None,
        ),
    )
    return draft


def approve(db, state, body, draft):
    check_version(body.rendered_hash, draft.rendered_hash)
    if draft.status != "human_review" or state.review.total != 4 or state.review.gaps:
        raise Problem(
            409, "not_reviewable", "Only an unapproved current 4/4 draft is eligible."
        )
    facts = check_sources(db, state.account, state.review, target(db))
    _, selection, email = compose_for(state, facts, draft.tone, draft.purpose)
    check_version(
        (selection, email), (draft.follow_up or draft.selection, draft.message)
    )
    check_sources(db, state.account, state.review, target(db))
    check_version(draft.rendered_hash, digest(encode(email.model_dump(mode="json"))))
    db.execute(
        """INSERT INTO draft_approvals(org_id,actor_id,prospect_id,draft_id,rendered_hash)
        VALUES (%s,%s,%s,%s,%s)""",
        (*scope(), state.account["id"], draft.id, draft.rendered_hash),
    )
    return read(db, draft=draft.id)

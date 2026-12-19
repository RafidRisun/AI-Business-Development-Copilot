"""Project human events in event order. Corrections supersede by identity."""

from dataclasses import dataclass
from datetime import UTC, datetime
from unicodedata import normalize
from zoneinfo import ZoneInfo

from app.core.settings import settings
from app.crm.schemas import Interaction, StageChange

EDGES = {
    "research": ("qualified", "parked"),
    "qualified": ("contacted", "parked"),
    "contacted": ("discovery", "parked"),
    "discovery": ("parked",),
    "parked": ("research",),
}


def business_day(now=None):
    return (now or datetime.now(UTC)).astimezone(ZoneInfo("Asia/Dhaka")).date()


def safe_cell(value):
    probe = normalize("NFKC", value).replace("\ufeff", "").lstrip()
    return (
        "'" + value
        if probe.startswith(("=", "+", "-", "@"))
        or value.startswith(("\t", "\r", "\n"))
        else value
    )


@dataclass
class History:
    row: dict
    interactions: list[Interaction]
    changes: list[StageChange]

    @property
    def active(self):
        return [i for i in self.interactions if not i.superseded]

    @property
    def resume_on(self):
        return max((i.resume_on for i in self.active if i.resume_on), default=None)

    def has(self, outcome):
        return any(i.outcome == outcome for i in self.active)

    @property
    def block(self):
        if self.has("opt_out"):
            return "suppressed"
        if self.row["stage"] == "parked":
            return "parked"
        if self.has("conflict"):
            return "conflict"
        if self.resume_on and self.resume_on > business_day():
            return "deferred"

    def contact(self, initial):
        if not initial or initial.status != "approved":
            return None
        cycle = max(
            (e.version for e in self.changes if e.stage == "research"), default=1
        )
        return next(
            (
                i
                for i in reversed(self.active)
                if i.version > cycle
                and i.outcome == "contact"
                and i.draft_id == initial.id
                and i.occurred_at >= initial.approved_at
            ),
            None,
        )

    def agreement(self, initial):
        contact = self.contact(initial)
        if contact:
            boundary = max(
                (
                    i.occurred_at
                    for i in self.active
                    if i.outcome in ("objection", "deferred")
                ),
                default=contact.occurred_at,
            )
            return next(
                (
                    i
                    for i in reversed(self.active)
                    if i.occurred_at > max(contact.occurred_at, boundary)
                    and i.outcome in ("agreed", "meeting_confirmed")
                ),
                None,
            )


def history(db, prospect):
    row = db.execute(
        "SELECT * FROM opportunities WHERE org_id=%s AND prospect_id=%s",
        (settings.org_id, prospect),
    ).fetchone()
    if not row:
        return None
    params = (settings.org_id, row["id"])
    events = [
        Interaction(**i)
        for i in db.execute(
            """
        SELECT id,actor_id,version,channel,direction,outcome,occurred_at,created_at,note,
        draft_id,corrects_id,correction_reason,resume_on FROM interactions
        WHERE org_id=%s AND opportunity_id=%s ORDER BY occurred_at,version""",
            params,
        )
    ]
    corrected = {i.corrects_id for i in events}
    for i in events:
        i.superseded = i.id in corrected
    changes = [
        StageChange(**e)
        for e in db.execute(
            """
        SELECT id,actor_id,previous,stage,reason,expected_version,version,created_at,
        evaluation_id,draft_id,interaction_id FROM stage_changes
        WHERE org_id=%s AND opportunity_id=%s ORDER BY version""",
            params,
        )
    ]
    return History(row, events, changes)


def allowed(state):
    crm = state.crm
    stage = crm.row["stage"]
    if stage == "parked":
        return ["research"]
    result = ["parked"]
    if (
        state.reason not in (None, "unmatched_trigger")
        or not state.review
        or state.review.total != 4
    ):
        return result
    if stage == "research" or (
        state.current(state.latest)
        and (
            stage == "qualified"
            and crm.contact(state.latest)
            or stage == "contacted"
            and crm.agreement(state.latest)
        )
    ):
        return list(EDGES[stage])
    return result


def follow_reason(state):
    if state.reason:
        return state.reason
    if not state.crm or state.crm.row["stage"] not in ("contacted", "discovery"):
        return "stage"
    if state.review.total != 4:
        return "missing_evidence"
    if not state.current(state.latest) or state.latest.status != "approved":
        return "approval"
    if not state.crm.contact(state.latest):
        return "contact"

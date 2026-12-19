"""Serialize all CRM mutations with the same prospect lock as approvals."""

from datetime import datetime

from app.core.evidence import require, scope
from app.core.session import Problem, check_version
from app.core.settings import settings
from app.crm.rules import allowed, business_day, history
from app.crm.schemas import CrmOpportunity
from app.drafts import store as drafts
from app.prospects.signals import signals


def load(db, opportunity, write=False):
    subject = require(
        db.execute(
            "SELECT prospect_id FROM opportunities WHERE org_id=%s AND id=%s",
            (settings.org_id, opportunity),
        ).fetchone()
    )
    state = drafts.load(db, subject["prospect_id"], write=write)
    check_version(opportunity, state.crm.row["id"])
    return state


def summary(db, state):
    crm = state.crm
    row = crm.row
    report = state.review
    current = report and not state.stale
    today = business_day()
    due = row["due_on"]
    paused = state.account["suppressed"] or crm.block
    urls = []
    if current:
        ids = {
            c.ref.id for c in report.manifest if c.ref.kind == "signal" and c.supports
        }
        urls = sorted(
            {
                s.url
                for s in signals(db, row["prospect_id"])
                if s.id in ids and s.state == "verified"
            }
        )
    return CrmOpportunity(
        **{
            k: row[k]
            for k in (
                "id",
                "prospect_id",
                "stage",
                "owner",
                "next_action",
                "due_on",
                "version",
            )
        },
        host=state.account["host"],
        suppressed=state.account["suppressed"] or crm.has("opt_out"),
        conflict=bool((report and report.conflict) or crm.has("conflict")),
        resume_on=crm.resume_on,
        due_status="paused"
        if paused
        else "overdue"
        if due < today
        else "today"
        if due == today
        else "upcoming",
        last_activity=row["updated_at"],
        evaluation_id=report.id if report else None,
        score_status="stale" if state.stale else "current" if report else "unreviewed",
        score=report.total if current else None,
        evidence_urls=urls,
    )


def audit(db, row, previous, reason, draft=None, event=None):
    db.execute(
        """INSERT INTO stage_changes(org_id,actor_id,prospect_id,opportunity_id,
        previous,stage,expected_version,version,reason,evaluation_id,draft_id,interaction_id)
        VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)""",
        (
            *scope(),
            row["prospect_id"],
            row["id"],
            previous,
            row["stage"],
            row["version"] - 1,
            row["version"],
            reason,
            row["evaluation_id"],
            draft,
            event,
        ),
    )


def create(db, body):
    state = drafts.load(db, body.prospect_id, write=True)
    if state.crm:
        row = state.crm.row
        if (row["owner"], row["next_action"], row["due_on"].isoformat()) != (
            body.owner,
            body.next_action,
            body.due_on,
        ):
            raise Problem(409, "duplicate", "This prospect already has an opportunity.")
        return 200, summary(db, state)
    row = db.execute(
        """INSERT INTO opportunities(org_id,actor_id,prospect_id,owner,next_action,due_on)
        VALUES(%s,%s,%s,%s,%s,%s) RETURNING *""",
        (*scope(), body.prospect_id, body.owner, body.next_action, body.due_on),
    ).fetchone()
    audit(db, row, None, "Operator opened research")
    state.crm = history(db, body.prospect_id)
    return 201, summary(db, state)


def advance(db, row, **updates):
    values = {**row, **updates, "actor_id": settings.operator_id}
    return require(
        db.execute(
            """UPDATE opportunities SET version=version+1,updated_at=clock_timestamp(),
        actor_id=%(actor_id)s,owner=%(owner)s,next_action=%(next_action)s,due_on=%(due_on)s,
        stage=%(stage)s,evaluation_id=%(evaluation_id)s
        WHERE org_id=%(org_id)s AND id=%(id)s AND version=%(version)s RETURNING *""",
            values,
        ).fetchone()
    )


def edit(db, state, body):
    advance(db, state.crm.row, **body.model_dump(exclude_unset=True))


def transition(db, state, body):
    if body.stage not in allowed(state):
        raise Problem(
            409, "stage", "Check stage, review, current approval and verified history."
        )
    crm = state.crm
    previous = crm.row["stage"]
    draft = event = None
    evaluation = crm.row["evaluation_id"]
    if body.stage == "research":
        evaluation = None
    elif body.stage != "parked":
        evaluation = state.review.id
        if body.stage in ("contacted", "discovery"):
            draft = state.latest.id
            event = (
                crm.contact(state.latest)
                if body.stage == "contacted"
                else crm.agreement(state.latest)
            ).id
    row = advance(
        db,
        crm.row,
        stage=body.stage,
        evaluation_id=evaluation,
        next_action=body.next_action or crm.row["next_action"],
        due_on=body.due_on or crm.row["due_on"],
    )
    audit(db, row, previous, body.reason, draft, event)


def record(db, state, body):
    crm = state.crm
    old = next((e for e in crm.active if e.id == body.corrects_id), None)
    if body.corrects_id and not old:
        raise Problem(
            409, "correction", "Select an active interaction on this opportunity."
        )
    if body.draft_id:
        draft = next(
            (d for d in (state.latest, state.follow) if d and d.id == body.draft_id),
            None,
        )
        if (
            not state.current(draft)
            or draft.status != "approved"
            or datetime.fromisoformat(body.occurred_at) < draft.approved_at
        ):
            raise Problem(
                409, "approval", "Check the approved revision and contact time."
            )
    row = advance(db, crm.row)
    db.execute(
        """INSERT INTO interactions(org_id,actor_id,opportunity_id,prospect_id,version,channel,direction,
        outcome,occurred_at,note,draft_id,resume_on,corrects_id,correction_reason)
        VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)""",
        (
            *scope(),
            row["id"],
            row["prospect_id"],
            row["version"],
            body.channel,
            body.direction,
            body.outcome,
            body.occurred_at,
            body.note,
            body.draft_id,
            body.resume_on,
            body.corrects_id,
            body.correction_reason,
        ),
    )
    if body.outcome == "opt_out" or (old and old.outcome == "opt_out"):
        # Never remove a pre-existing, independently imposed suppression.
        blocked = history(db, row["prospect_id"]).has("opt_out")
        db.execute(
            """UPDATE prospects SET suppressed=%s,suppression_reason=%s,
            updated_at=clock_timestamp(),version=version+1 WHERE org_id=%s AND id=%s
            AND (NOT suppressed OR suppression_reason='crm_opt_out') AND suppressed<>%s""",
            (
                blocked,
                "crm_opt_out" if blocked else None,
                settings.org_id,
                row["prospect_id"],
                blocked,
            ),
        )

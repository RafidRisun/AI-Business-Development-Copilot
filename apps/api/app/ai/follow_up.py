"""Local follow-up templates. Only isolated tests can inject a LangChain callable."""

from app.ai.context import encode, execute, pair_data
from app.ai.contracts import FollowUpV1, InteractionRef, Ref
from app.ai.grounding import topic_in
from app.ai.outreach import select_pair
from app.core.session import Problem
from app.crm.rules import allowed, business_day, follow_reason
from app.drafts.schemas import FollowEmail

provider = None


def event_item(event):
    # Keep the attributed outcome and timing, never raw notes or correction prose.
    return {
        "id": event.id,
        "ids": [event.id],
        "outcome": event.outcome,
        "at": event.occurred_at,
        "channel": event.channel,
        "direction": event.direction,
        "corrects": event.corrects_id,
        "resume": event.resume_on,
        "version": event.version,
    }


def interaction(event):
    return InteractionRef(kind="interaction", id=event.id)


def compose(state, facts, tone):
    if follow_reason(state):
        raise Problem(409, "blocked", "Check contact history and approval.")
    crm = state.crm
    row = crm.row
    review = state.review
    pair = select_pair(review)
    stages = allowed(state)
    active = crm.active
    latest = active[-1]
    # Eligibility requires the current initial approval. The newest outbound
    # record may instead refer to an approved follow-up.
    contact = next(e for e in reversed(active) if e.outcome == "contact")
    agreement = crm.agreement(state.latest)
    objections = [e for e in active if e.outcome == "objection"]
    mandatory = {e.id: e for e in [latest, contact, agreement, *objections] if e}
    items = [
        pair_data(pair, facts[pair.signal_id]),
        *[event_item(e) for e in mandatory.values()],
    ]
    required = len(items)
    items.extend(event_item(e) for e in reversed(active[-3:]) if e.id not in mandatory)
    task = {
        "evaluation": review.id,
        "fit": review.total,
        "profile": [review.region, review.industry],
        "role": state.role,
        "tone": tone,
        "stage": row["stage"],
        "allowed": stages,
        "version": row["version"],
        "opportunity": row["id"],
        "contact": contact.id,
        "latest": latest.id,
        "as_of": business_day(),
        "evidence_version": state.account["evidence_version"],
        "requested": row["next_action"],
        "approved": state.latest.id,
    }
    response = {
        "agreed": "agenda",
        "meeting_confirmed": "agenda",
        "reply": "acknowledge",
        "follow_up_requested": "request",
        "deferred": "request",
    }.get(latest.outcome, "check_in")
    if objections:
        response = "address"
    proposal = "discovery" if "discovery" in stages and not objections else None
    expected = {
        "latest": interaction(latest).model_dump(),
        "objections": [interaction(i).model_dump() for i in objections],
        "response": response,
        "proof": Ref(kind="proof", id=pair.proof_id).model_dump(),
        "next_action": {"address": "clarify", "agenda": "agenda"}.get(
            response, "discuss"
        ),
        "proposed_stage": proposal,
    }

    def validate(raw, included):
        result = FollowUpV1.model_validate_json(raw).root
        if result.status == "ok":
            actual = result.result.model_dump()
            if (
                result.gaps
                or actual != expected
                or not set(mandatory).issubset({item["id"] for item in included})
                or pair.proof_id != included[0]["id"]
            ):
                raise ValueError("Unsupported follow-up")
        return result

    run = execute("follow_up", task, items, required, provider, validate)
    if run.status in ("blocked", "insufficient_evidence"):
        return run, None, None
    if run.status not in ("disabled", "ok"):
        raise Problem(
            503,
            run.status,
            "Follow-up unavailable. Check the evidence and context budget.",
        )
    raw = encode(
        run.selection
        or {
            "task": "follow_up",
            "schema_version": "v1",
            "status": "ok",
            "result": expected,
            "gaps": [],
        }
    )
    if len(raw.encode()) > 800:
        raise Problem(503, "context_overflow", "Too many required references.")
    selection = validate(raw, items).result
    return run, selection, render(selection, pair, tone, interaction(contact))


def render(selection, pair, tone, contact):
    opening = {
        "check_in": "I’m following up on my earlier outreach.",
        "acknowledge": "Thank you for your reply.",
        "address": "Thank you for raising your concerns. I’d like to understand them before suggesting a next step.",
        "request": "I’m following up as requested.",
        "agenda": "Thank you for agreeing to a discussion.",
    }[selection.response]
    topic = topic_in(pair.use_case, pair.excerpt)
    source = "service description" if pair.kind == "service" else "case study"
    proof = (
        f"Our {source} discusses {topic}."
        if topic
        else f"We have a {source} that may be relevant."
    )
    question = {
        "discuss": "Would a short conversation be useful?",
        "agenda": "Which questions would you like us to cover?",
        "clarify": "What would you like us to clarify first?",
    }[selection.next_action]
    if tone == "consultative":
        question = "If helpful, we could start with one question. " + question
    body = f"Hello,\n\n{opening}\n\n{proof}\n\n{question}"
    if len(body.split()) > 90:
        raise ValueError("Follow-up too long")
    return FollowEmail(
        subject="Following up",
        body=body,
        questions=[],
        claims={
            "opening": selection.objections
            or [contact if selection.response == "check_in" else selection.latest],
            "proof": [selection.proof],
        },
    )

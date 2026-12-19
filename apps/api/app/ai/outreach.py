"""Assemble a fresh, initial-outreach context from the checked review."""

from app.ai.context import encode, execute, pair_data
from app.ai.contracts import Ref
from app.ai.grounding import render, validate
from app.core.session import Problem


def select_pair(review):
    if review.conflict or set(review.gaps) - {"R"}:
        return None
    trigger = review.factors[1].refs[0].id
    return next(
        (
            p
            for p in review.matches
            if p.signal_id == trigger and p.relation == "possible_application"
        ),
        None,
    )


def compose(review, signal, role, tone, provider=None):
    pair = select_pair(review)
    if not pair or pair.signal_id != signal.id or signal.kind != "event":
        raise ValueError("Requires matching event proof")
    event = Ref(kind="signal", id=signal.id)
    proof = Ref(kind="proof", id=pair.proof_id)
    related = next(
        (
            p
            for p in review.matches
            if pair.kind == "service"
            and p.kind == "case_study"
            and (p.signal_id, p.seller, p.use_case)
            == (signal.id, pair.seller, pair.use_case)
        ),
        None,
    )
    items = [pair_data(pair, signal)]
    if related:
        items.append(pair_data(related, signal))
    gaps = {f.key: f.gap for f in review.factors if not f.points}
    state = {
        "evaluation": review.id,
        "as_of": review.reviewed_at.date(),
        "role": role,
        "tone": tone,
        "gaps": gaps,
        "conflict": review.conflict,
        "purpose": "initial",
    }

    def checked(raw, included):
        case = (
            Ref(kind="proof", id=related.proof_id)
            if related and len(included) == 2
            else None
        )
        return validate(raw, event, proof, case, role, tone, gaps)

    run = execute("outreach", state, items, 1, provider, checked)
    if run.status == "disabled":
        # Explicit local templates pass through the same contract. Never repair a failed replay.
        direct = tone == "direct"
        result = {
            "role": role,
            "tone": tone,
            "subject": "update" if direct else "question",
            "opening": event.model_dump(),
            "proof": proof.model_dump(),
            "case": None,
            "request": "discuss" if direct else "compare",
            "questions": [
                {"intent": i, "ref": event.model_dump()}
                for i in ("workflow", "constraints", "ownership")
            ],
        }
        selection = checked(
            encode(
                {
                    "task": "outreach",
                    "schema_version": "v1",
                    "status": "ok",
                    "result": result,
                    "gaps": [{"field": k, "reason": v} for k, v in gaps.items()],
                }
            ),
            items,
        ).result
    elif run.status == "ok":
        selection = checked(encode(run.selection), items).result
    elif run.status in ("insufficient_evidence", "blocked"):
        return run, None, None
    else:
        raise Problem(
            503, run.status, "Outreach unavailable. Check the evidence selection."
        )
    return (
        run,
        selection,
        render(
            selection,
            signal.published_on,
            pair.use_case,
            pair.kind,
            signal.excerpt,
            pair.excerpt,
        ),
    )

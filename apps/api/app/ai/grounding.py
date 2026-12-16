"""Only reviewed wording can reach the email. Excerpts remain reviewer evidence."""

from datetime import date

from pydantic import Field

from app.ai.contracts import Outreach, OutreachV1, Ref, check_gaps
from app.prospects.schemas import Contract


class Email(Contract):
    subject: str
    body: str
    questions: list[str] = Field(min_length=3, max_length=3)
    claims: dict[str, list[Ref]]


def validate(raw, event, proof, case, role, tone, gaps):
    output = OutreachV1.model_validate_json(raw).root
    check_gaps(output, gaps)
    if output.status == "ok":
        result = output.result
        if (
            (result.role, result.tone) != (role, tone)
            or result.opening != event
            or result.proof != proof
            or (result.case is not None and result.case != case)
            or any(q.ref != event for q in result.questions)
        ):
            raise ValueError("Unsupported outreach selection")
    return output


# Never interpolate instructions, names, snippets or arbitrary tags into copy.
TOPICS = {
    "inventory": "inventory",
    "inventory_sync": "inventory synchronization",
    "checkout": "checkout",
    "checkout_regression": "checkout regression testing",
    "dispatch": "dispatch",
}


def render(selection: Outreach, published: str, tag: str, kind: str) -> Email:
    day = date.fromisoformat(published)
    when = f"{day.day} {day:%B %Y}"
    topic = TOPICS.get(tag)
    subject = (
        "A question about" if selection.subject == "question" else "Regarding"
    ) + f" your {when} update"
    opening = f"I read your update published on {when}."
    if selection.tone == "consultative":
        opening = f"Your update on {when} caught my attention."
    source = "service description" if kind == "service" else "case study"
    proof = (
        f"Our {source} covers {topic}."
        if topic
        else f"We have a {source} that may be relevant."
    )
    claims = {
        "subject": [selection.opening],
        "opening": [selection.opening],
        "proof": [selection.proof],
    }
    if selection.case:
        claims["case"] = [selection.case]
        proof += (
            " We also have a case study on that topic."
            if topic
            else " We also have a case study."
        )
    request = (
        "Would you be open to a brief discussion?"
        if selection.request == "discuss"
        else "Would it help to compare approaches in a short call?"
    )
    body = "\n\n".join(["Hello,", opening + " " + proof, request])
    questions = {
        "workflow": f"How would you approach testing {topic or 'a change like this'}?",
        "constraints": "What constraints, if any, would shape that testing?",
        "ownership": "Who would be best placed to decide what to test?",
    }
    if len(subject.split()) > 12 or len(body.split()) > 120:
        raise ValueError("Outreach length exceeded")
    return Email(
        subject=subject,
        body=body,
        questions=[questions[q.intent] for q in selection.questions],
        claims={**claims, **{q.intent: [q.ref] for q in selection.questions}},
    )

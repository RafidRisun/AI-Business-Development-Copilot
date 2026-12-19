"""Only reviewed wording can reach the email. Excerpts remain reviewer evidence."""

import re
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
INVENTORY = (
    "inventory synchronization",
    "stock updates",
    "rapid delivery",
    "inventory",
)
CHECKOUT = (
    "checkout regression testing",
    "checkout testing",
    "online checkout",
    "checkout",
)
TOPICS = {
    "inventory": INVENTORY,
    "inventory_sync": INVENTORY,
    "checkout": CHECKOUT,
    "checkout_regression": CHECKOUT,
    "dispatch": ("depot dispatch", "regional depot", "dispatch"),
}


def topic_in(tag, excerpt):
    for phrase in TOPICS.get(tag, ()):
        if re.search(r"\b" + re.escape(phrase) + r"\b", excerpt.casefold()):
            return phrase
    return None


def render(
    selection: Outreach,
    published: str,
    tag: str,
    kind: str,
    event_text: str,
    proof_text: str,
) -> Email:
    day = date.fromisoformat(published)
    when = f"{day.day} {day:%B %Y}"
    event = topic_in(tag, event_text)
    topic = topic_in(tag, proof_text)
    prefix = "A question about" if selection.subject == "question" else "Regarding"
    label = event if event == "stock updates" else f"{event or when} update"
    subject = f"{prefix} your {label}"
    opening = f"I'm writing about your {when} update."
    if selection.tone == "consultative":
        opening = f"In light of your {when} update, it may be worth comparing testing approaches."
    source = "service description" if kind == "service" else "case study"
    proof = (
        f"Our {source} discusses {topic}."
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
        proof += " We also have a case study."
    request = (
        "Would you be open to a brief discussion?"
        if selection.request == "discuss"
        else "Would it help to compare approaches in a short call?"
    )
    body = "\n\n".join(["Hello,", opening + " " + proof, request])
    workflow = {
        "inventory": "How would you test whether inventory stays in sync across channels?",
        "inventory_sync": "How would you check stock levels after a cancellation?",
        "checkout": "Which checkout steps would you test first after a change?",
        "checkout_regression": "Which checkout steps would you include in a regression test?",
        "dispatch": "How would you test a change to the dispatch process?",
    }
    questions = {
        "workflow": workflow.get(
            tag, "How would you approach testing a change like this?"
        ),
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

from datetime import date
from typing import Annotated

from pydantic import AfterValidator

from app.core.session import Problem
from app.core.settings import settings


def scope():
    return settings.org_id, settings.operator_id


def reviewer(request):
    if not request.state.can_review:
        raise Problem(403, "denied", "Review permission required.")


def check_reviewer(db):
    if not db.execute(
        """SELECT id FROM operators WHERE org_id=%s AND id=%s
        AND active AND can_review FOR SHARE""",
        scope(),
    ).fetchone():
        raise Problem(403, "denied", "Review permission required.")


def require(row):
    if not row:
        raise Problem(404, "not_found", "Evidence not found.")
    return row


def record(db, source_id, action, reason):
    db.execute(
        """INSERT INTO review_events(org_id,actor_id,source_id,decision,reason)
    VALUES (%s,%s,%s,%s,%s)""",
        (*scope(), source_id, action, reason),
    )


def normalized(values):
    return sorted({s.strip().casefold().replace(" ", "_") for s in values})


def valid_day(value):
    if date.fromisoformat(value).isoformat() != value:
        raise ValueError("Use YYYY-MM-DD")
    return value


Day = Annotated[str, AfterValidator(valid_day)]


def invalid():
    return Problem(
        422, "invalid_evidence", "Check source, permission, tags and passage selection."
    )

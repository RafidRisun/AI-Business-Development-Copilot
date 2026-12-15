from datetime import UTC, datetime
from typing import Literal
from uuid import UUID, uuid4

from pydantic import Field

from app.core.session import Problem
from app.prospects.schemas import Contract, Target

Key = Literal["M", "T", "P", "R"]
REASONS = {
    "M": "Verify the company's region and industry against your target.",
    "T": "Find a relevant event published in the last 90 days.",
    "P": "Match a verified event or need to approved seller evidence.",
    "R": "Verify a public contact route for the buyer's team.",
}


class Factor(Contract):
    key: Key
    weight: int
    points: int = Field(ge=0, le=1)
    refs: list[UUID]
    reason: str


class Review(Contract):
    id: UUID
    target_id: UUID
    reviewed_at: datetime
    rubric: str
    factors: list[Factor] = Field(min_length=4, max_length=4)
    total: int = Field(ge=0, le=4)
    gaps: list[Key]
    next_action: Literal["park"]
    retrieval: Literal["skipped_no_verified_need_or_event"]
    matches: list[UUID]
    model_calls: int
    generation: Literal["disabled"]


def review_without_evidence(target: Target, evidence_version: int) -> Review:
    # The initial version has no signals. Never misclassify later evidence as missing.
    if evidence_version != 0 or target.rubric != "v1":
        raise Problem(
            503, "unsupported_review", "This review requires evidence processing."
        )
    factors = [
        Factor(key=key, weight=weight, points=0, refs=[], reason=reason)
        for (key, reason), weight in zip(REASONS.items(), target.weights, strict=True)
    ]
    return Review(
        id=uuid4(),
        target_id=target.id,
        reviewed_at=datetime.now(UTC),
        rubric=target.rubric,
        factors=factors,
        total=sum(f.points for f in factors),
        gaps=[f.key for f in factors if not f.points],
        next_action="park",
        retrieval="skipped_no_verified_need_or_event",
        matches=[],
        model_calls=0,
        generation="disabled",
    )

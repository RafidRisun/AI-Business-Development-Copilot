from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import Field, model_validator

from app.ai.context import TaskRun
from app.ai.contracts import Key, Reason, Ref
from app.ai.retrieval import Pair
from app.prospects.schemas import Contract

REASONS = {
    "M": "Verify the company's region and industry against your target.",
    "T": "Find a relevant event published in the last 90 days.",
    "P": "Match a verified event or need to approved seller evidence.",
    "R": "Verify a public contact route for the buyer's team.",
}


class Factor(Contract):
    key: Key
    weight: int = Field(ge=1, le=1)
    points: int = Field(ge=0, le=1)
    refs: list[Ref]
    gap: Reason | None = None
    reason: str


class Citation(Contract):
    ref: Ref
    supports: list[Key]
    source_id: UUID
    checksum: str
    version: int
    start: int
    end: int
    expires_at: datetime | None


class Review(Contract):
    id: UUID
    target_id: UUID
    reviewed_at: datetime
    rubric: str
    factors: list[Factor] = Field(min_length=4, max_length=4)
    total: int = Field(ge=0, le=4)
    gaps: list[Key]
    next_action: Literal["park", "research", "review"]
    retrieval: Literal["hybrid", "empty_catalog", "skipped_no_verified_need_or_event"]
    matches: list[Pair]
    model_calls: int
    generation: Literal["disabled", "test_replay"]

    configuration: str | None = None
    search_gaps: list[str] = Field(default_factory=list)
    event_date: str | None = None
    region: str | None = None
    industry: str | None = None
    first_expiry: datetime | None = None
    manifest: list[Citation] = Field(default_factory=list)
    tasks: list[TaskRun] = Field(default_factory=list)
    exclusions: dict[str, Reason] = Field(default_factory=dict)
    conflict: bool = False

    @model_validator(mode="after")
    def reconcile(self):
        keys = [f.key for f in self.factors]
        permitted = {(c.ref.kind, c.ref.id): c.supports for c in self.manifest}
        if len(permitted) != len(self.manifest):
            raise ValueError("Duplicate evidence")
        if (
            keys != list("MTPR")
            or self.total != sum(f.points for f in self.factors)
            or self.gaps != [f.key for f in self.factors if not f.points]
        ):
            raise ValueError("Invalid ledger")
        for f in self.factors:
            expected = (
                (["signal", "proof"] if f.key == "P" else ["signal"])
                if f.points
                else []
            )
            if [r.kind for r in f.refs] != expected or any(
                f.key not in permitted.get((r.kind, r.id), []) for r in f.refs
            ):
                raise ValueError("Invalid evidence binding")
        if self.matches:
            p = self.matches[0]
            if [r.id for r in self.factors[2].refs] != [p.signal_id, p.proof_id]:
                raise ValueError("Unsupported proof")
        return self

from datetime import datetime
from typing import Annotated, Literal
from uuid import UUID

from pydantic import BeforeValidator, ConfigDict, Field, model_validator

from app.ai.context import TaskRun
from app.ai.contracts import Key, Outreach, Tone, canonical
from app.ai.grounding import Email
from app.prospects.schemas import Contract, Label
from app.reviews.ledger import Citation


class InitialRequest(Contract):
    evaluation_id: Annotated[UUID, BeforeValidator(canonical)]
    purpose: Literal["initial"]
    role: Label
    tone: Tone


class RevisionRequest(Contract):
    tone: Tone


class ConfirmDraft(Contract):
    reviewed: bool
    rendered_hash: str = Field(pattern="^[0-9a-f]{64}$")

    @model_validator(mode="after")
    def confirmed(self):
        if not self.reviewed:
            raise ValueError("Confirm the sources")
        return self


class Draft(Contract):
    model_config = ConfigDict(serialize_by_alias=True)
    id: UUID
    evaluation_id: UUID
    role: str
    tone: Tone
    revision: int
    status: Literal["preview_only", "human_review", "approved", "historical", "blocked"]
    reason: str | None = None
    gaps: list[Key]
    message: Email | None = Field(default=None, alias="copy")
    rendered_hash: str | None = None
    approved_at: datetime | None = None
    task: TaskRun | None = None
    manifest: list[Citation] = Field(default_factory=list)
    selection: Outreach | None = None


class DraftPanel(Contract):
    latest: Draft | None
    role: str | None
    reason: str | None
    evaluation_id: UUID | None

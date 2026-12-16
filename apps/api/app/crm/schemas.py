from datetime import UTC, date, datetime
from typing import Annotated, Literal
from uuid import UUID
from zoneinfo import ZoneInfo

from pydantic import BeforeValidator, Field, field_validator, model_validator

from app.ai.contracts import canonical
from app.core.evidence import Day
from app.prospects.schemas import Contract, Label

Id = Annotated[UUID, BeforeValidator(canonical)]
Stage = Literal["research", "qualified", "contacted", "discovery", "parked"]
Due = Literal["today", "overdue", "upcoming", "paused"]


class Confirmation(Contract):
    confirmed: bool

    @field_validator("confirmed")
    @classmethod
    def required(cls, value):
        if not value:
            raise ValueError("Confirm action")
        return value


class CreateOpportunity(Confirmation):
    prospect_id: Id
    owner: Label
    next_action: Label
    due_on: Day


class EditTask(Contract):
    owner: Label | None = None
    next_action: Label | None = None
    due_on: Day | None = None

    @model_validator(mode="after")
    def supplied(self):
        if (
            not self.model_fields_set
            or None in self.model_dump(exclude_unset=True).values()
        ):
            raise ValueError("Supply a task change")
        return self


class Transition(Confirmation):
    stage: Stage
    reason: Label
    next_action: Label | None = None
    due_on: Day | None = None

    @model_validator(mode="after")
    def reopen(self):
        if (self.next_action is None) != (self.due_on is None) or (
            self.stage == "research" and not self.next_action
        ):
            raise ValueError("Provide the next action and date together")
        return self


class LogInteraction(Contract):
    channel: Literal["email", "phone", "meeting"]
    direction: Literal["inbound", "outbound"]
    outcome: Literal[
        "contact",
        "reply",
        "agreed",
        "meeting_confirmed",
        "receipt",
        "objection",
        "follow_up_requested",
        "deferred",
        "opt_out",
        "conflict",
        "note",
    ]
    occurred_at: str = Field(
        pattern=r"^\d{4}-\d\d-\d\dT\d\d:\d\d(:\d\d(\.\d{1,6})?)?(Z|[+-]\d\d:\d\d)$"
    )
    verified: bool
    note: str = Field(min_length=1, max_length=600, pattern=r"^[^\x00]+$")
    draft_id: Id | None = None
    corrects_id: Id | None = None
    correction_reason: Label | None = None
    resume_on: Day | None = None

    @model_validator(mode="after")
    def consistency(self):
        when = datetime.fromisoformat(self.occurred_at)
        if not self.verified or when > datetime.now(UTC):
            raise ValueError("Verify a past event")
        if (self.outcome == "deferred") != bool(self.resume_on):
            raise ValueError("Deferrals require a date")
        if (
            self.resume_on
            and date.fromisoformat(self.resume_on)
            < when.astimezone(ZoneInfo("Asia/Dhaka")).date()
        ):
            raise ValueError("The resume date precedes the request")
        if bool(self.corrects_id) != bool(self.correction_reason):
            raise ValueError("Identify and explain a correction")
        if self.outcome == "contact":
            if self.direction != "outbound" or not self.draft_id:
                raise ValueError("Identify the actual approved outreach")
        elif self.outcome not in ("note", "conflict") and self.direction != "inbound":
            raise ValueError("Buyer outcomes need inbound evidence")
        return self


class Interaction(Contract):
    id: UUID
    actor_id: UUID
    version: int
    channel: str
    direction: str
    outcome: str
    occurred_at: datetime
    created_at: datetime
    note: str
    draft_id: UUID | None
    corrects_id: UUID | None
    correction_reason: str | None
    resume_on: date | None
    superseded: bool = False


class StageChange(Contract):
    id: UUID
    actor_id: UUID
    previous: Stage | None
    stage: Stage
    reason: str
    expected_version: int
    version: int
    created_at: datetime
    evaluation_id: UUID | None
    draft_id: UUID | None
    interaction_id: UUID | None


class CrmOpportunity(Contract):
    id: UUID
    prospect_id: UUID
    host: str
    version: int
    stage: Stage
    owner: str
    next_action: str
    due_on: date
    due_status: Due
    last_activity: datetime
    suppressed: bool
    resume_on: date | None
    conflict: bool
    evaluation_id: UUID | None
    score_status: Literal["stale", "current", "unreviewed"]
    score: int | None
    evidence_urls: list[str]


class Pipeline(Contract):
    items: list[CrmOpportunity]
    owners: list[str]
    counts: dict[str, int]
    today: date

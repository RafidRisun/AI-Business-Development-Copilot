"""Selection-only schemas. A valid UUID still needs a task-local support check."""

from typing import Annotated, Literal
from uuid import UUID

from pydantic import BeforeValidator, ConfigDict, Field, RootModel, field_validator

from app.prospects.schemas import Contract, Label

Key = Literal["M", "T", "P", "R"]
Reason = Literal[
    "missing",
    "disputed",
    "incompatible",
    "stale",
    "unverified",
    "revoked",
    "future",
    "undated",
    "suppressed",
]


def canonical(value):
    if isinstance(value, UUID):
        return value
    if not isinstance(value, str) or str(UUID(value)) != value:
        raise ValueError("Noncanonical reference")
    return UUID(value)


class Selection(Contract):
    model_config = ConfigDict(str_strip_whitespace=False)


class Ref(Selection):
    kind: Literal["signal", "proof"]
    id: Annotated[UUID, BeforeValidator(canonical)]


class Gap(Selection):
    field: Literal["M", "T", "P", "R", "case"]
    reason: Reason


class Match(Selection):
    signal: Ref
    proof: Ref
    use_case: Label
    relation: Literal["stated_need", "possible_application"]
    rationale: Literal["need_match", "event_hypothesis"]
    case: Ref | None


class Matches(Selection):
    matches: list[Match] = Field(min_length=1, max_length=3)


class Explanation(Selection):
    key: Key
    refs: list[Ref] = Field(max_length=2)


class Qualification(Selection):
    factors: list[Explanation] = Field(min_length=4, max_length=4)
    question: Key | None


class Success[Task, Result](Selection):
    task: Task
    schema_version: Literal["v1"]
    status: Literal["ok"]
    result: Result
    gaps: list[Gap] = Field(max_length=5)


class Refusal[Task](Selection):
    task: Task
    schema_version: Literal["v1"]
    status: Literal["insufficient_evidence", "blocked"]
    gaps: list[Gap] = Field(min_length=1, max_length=5)


Solution = Literal["solution_match"]
Qualify = Literal["qualification"]


class SolutionMatchV1(
    RootModel[
        Annotated[
            Success[Solution, Matches] | Refusal[Solution],
            Field(discriminator="status"),
        ]
    ]
):
    pass


class QualificationV1(
    RootModel[
        Annotated[
            Success[Qualify, Qualification] | Refusal[Qualify],
            Field(discriminator="status"),
        ]
    ]
):
    pass


Tone = Literal["direct", "consultative"]
Initial = Literal["outreach"]


class Question(Selection):
    intent: Literal["workflow", "constraints", "ownership"]
    ref: Ref


class Outreach(Selection):
    role: Label
    tone: Tone
    subject: Literal["update", "question"]
    opening: Ref
    proof: Ref
    case: Ref | None
    request: Literal["discuss", "compare"]
    questions: list[Question] = Field(min_length=3, max_length=3)

    @field_validator("questions")
    @classmethod
    def distinct(cls, questions):
        if len({q.intent for q in questions}) != 3:
            raise ValueError("Repeat question intent")
        return questions


class OutreachV1(
    RootModel[
        Annotated[
            Success[Initial, Outreach] | Refusal[Initial],
            Field(discriminator="status"),
        ]
    ]
):
    pass


class InteractionRef(Selection):
    kind: Literal["interaction"]
    id: Annotated[UUID, BeforeValidator(canonical)]


class FollowUp(Selection):
    latest: InteractionRef
    objections: list[InteractionRef] = Field(max_length=12)
    response: Literal["check_in", "acknowledge", "address", "request", "agenda"]
    proof: Ref
    next_action: Literal["discuss", "clarify", "agenda"]
    proposed_stage: Literal["discovery"] | None


Follow = Literal["follow_up"]


class FollowUpV1(
    RootModel[
        Annotated[
            Success[Follow, FollowUp] | Refusal[Follow], Field(discriminator="status")
        ]
    ]
):
    pass


def check_gaps(output, expected):
    actual = {g.field: g.reason for g in output.gaps}
    if len(actual) != len(output.gaps) or actual != expected:
        raise ValueError("Unsubstantiated gaps")

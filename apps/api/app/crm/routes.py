import csv
from io import StringIO
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Query, Request, Response

from app.core.evidence import check_reviewer
from app.core.session import DB, Key, Version, capture_payload, check_version, mutate
from app.core.settings import settings
from app.crm import store
from app.crm.rules import EDGES, allowed, business_day, follow_reason, safe_cell
from app.crm.schemas import (
    CreateOpportunity,
    CrmOpportunity,
    Due,
    EditTask,
    Interaction,
    LogInteraction,
    Pipeline,
    Stage,
    StageChange,
    Transition,
)
from app.drafts.schemas import Draft
from app.prospects.schemas import Contract

router = APIRouter(prefix="/v1", dependencies=[Depends(capture_payload)])


class OpportunityDetail(CrmOpportunity):
    interactions: list[Interaction]
    changes: list[StageChange]
    permitted: list[Stage]
    approved_initial: UUID | None
    follow: Draft | None
    follow_reason: str | None
    role: str | None


class Filters(Contract):
    stage: Stage | None = None
    owner: str | None = None
    due: Due | None = None


FiltersQuery = Annotated[Filters, Query()]


@router.get("/opportunities")
def board(db: DB, filters: FiltersQuery) -> Pipeline:
    rows = db.execute(
        """SELECT id FROM opportunities WHERE org_id=%s ORDER BY id""",
        (settings.org_id,),
    ).fetchall()
    items = []
    owners = set()
    counts = dict.fromkeys(EDGES, 0)
    for row in rows:
        item = store.summary(db, store.load(db, row["id"]))
        owners.add(item.owner)
        if (
            filters.owner
            and filters.owner != item.owner
            or filters.due
            and filters.due != item.due_status
        ):
            continue
        counts[item.stage] += 1
        if not filters.stage or item.stage == filters.stage:
            items.append(item)
    items.sort(key=lambda r: (r.due_status == "paused", r.due_on, r.host))
    return Pipeline(
        items=items, counts=counts, owners=sorted(owners), today=business_day()
    )


@router.get("/pipeline.csv", response_class=Response)
def export(db: DB, filters: FiltersQuery):
    out = StringIO(newline="")
    writer = csv.writer(out)
    writer.writerow(
        [
            "host",
            "owner",
            "stage",
            "score_status",
            "score",
            "next_action",
            "due_on",
            "due_status",
            "suppressed",
            "resume_on",
            "evidence_urls",
        ]
    )
    for item in board(db, filters).items:
        writer.writerow(
            [
                safe_cell(item.host),
                safe_cell(item.owner),
                item.stage,
                item.score_status,
                item.score,
                safe_cell(item.next_action),
                item.due_on,
                item.due_status,
                item.suppressed,
                item.resume_on,
                safe_cell(" ".join(item.evidence_urls)),
            ]
        )
    return Response(
        out.getvalue().encode("utf-8-sig"),
        media_type="text/csv",
        headers={"Content-Disposition": 'attachment; filename="pipeline.csv"'},
    )


@router.get("/opportunities/{opportunity}")
def detail(opportunity: UUID, db: DB) -> OpportunityDetail:
    state = store.load(db, opportunity)
    initial = state.view(state.latest)
    return OpportunityDetail(
        **store.summary(db, state).model_dump(),
        interactions=state.crm.interactions,
        changes=state.crm.changes,
        permitted=allowed(state),
        approved_initial=initial.id
        if initial and initial.status == "approved"
        else None,
        follow=state.view(state.follow),
        follow_reason=follow_reason(state),
        role=state.role,
    )


def write(
    db, request, response, key, body, operation=None, opportunity=None, version=None
):
    check_reviewer(db)

    def perform():
        if not opportunity:
            return store.create(db, body)
        state = store.load(db, opportunity, write=True)
        check_version(version, state.crm.row["version"])
        operation(db, state, body)
        return (200 if operation == store.edit else 201), store.summary(
            db, store.load(db, opportunity)
        )

    def fresh(saved):
        current = store.summary(db, store.load(db, UUID(saved["id"])))
        check_version(saved, current.model_dump(mode="json"))

    return CrmOpportunity.model_validate_json(
        mutate(db, request, response, key, perform, fresh)
    )


@router.post(
    "/opportunities", status_code=201, responses={200: {"model": CrmOpportunity}}
)
def create(
    body: CreateOpportunity, key: Key, db: DB, request: Request, response: Response
) -> CrmOpportunity:
    return write(db, request, response, key, body)


@router.patch("/opportunities/{opportunity}")
def edit(
    opportunity: UUID,
    body: EditTask,
    version: Version,
    key: Key,
    db: DB,
    request: Request,
    response: Response,
) -> CrmOpportunity:
    return write(db, request, response, key, body, store.edit, opportunity, version)


@router.post("/opportunities/{opportunity}/interactions", status_code=201)
def record(
    opportunity: UUID,
    body: LogInteraction,
    version: Version,
    key: Key,
    db: DB,
    request: Request,
    response: Response,
) -> CrmOpportunity:
    return write(db, request, response, key, body, store.record, opportunity, version)


@router.post("/opportunities/{opportunity}/transitions", status_code=201)
def transition(
    opportunity: UUID,
    body: Transition,
    version: Version,
    key: Key,
    db: DB,
    request: Request,
    response: Response,
) -> CrmOpportunity:
    return write(
        db, request, response, key, body, store.transition, opportunity, version
    )

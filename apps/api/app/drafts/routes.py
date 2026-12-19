import json
from uuid import UUID

from fastapi import APIRouter, Depends, Request, Response

from app.core.evidence import check_reviewer, require
from app.core.session import (
    DB,
    Key,
    Problem,
    Version,
    capture_payload,
    check_version,
    mutate,
)
from app.core.settings import settings
from app.crm.rules import follow_reason
from app.drafts import store
from app.drafts.schemas import (
    ConfirmDraft,
    Draft,
    DraftPanel,
    FollowRequest,
    InitialRequest,
    RevisionRequest,
)

router = APIRouter(prefix="/v1", dependencies=[Depends(capture_payload)])


def subject(db, draft_id):
    return require(
        db.execute(
            "SELECT prospect_id FROM drafts WHERE org_id=%s AND id=%s",
            (settings.org_id, draft_id),
        ).fetchone()
    )["prospect_id"]


@router.get("/prospects/{account_id}/drafts")
def panel(account_id: UUID, db: DB) -> DraftPanel:
    state = store.load(db, account_id)
    return DraftPanel(
        latest=state.view(state.latest),
        role=state.role,
        reason=state.reason,
        evaluation_id=state.review.id if state.review else None,
    )


@router.get("/drafts/{draft_id}")
def get(draft_id: UUID, db: DB) -> Draft:
    state = store.load(db, subject(db, draft_id))
    return state.view(store.read(db, draft=draft_id))


def write(db, request, response, key, account_id, operation):
    check_reviewer(db)

    def create():
        return operation(store.load(db, account_id, write=True))

    def fresh(saved):
        state = store.load(db, account_id)
        # Day 4 receipts predate the purpose and opportunity fields.
        saved = Draft.model_validate_json(json.dumps(saved)).model_dump(mode="json")
        if saved["status"] == "blocked":
            reason = (
                follow_reason(state)
                if saved["purpose"] == "follow_up"
                else state.reason
            )
            check_version(saved["reason"], reason)
            if saved["opportunity_version"] is not None:
                check_version(saved["opportunity_version"], state.crm.row["version"])
            check_version(
                saved["evaluation_id"], str(state.review.id) if state.review else None
            )
        else:
            current = state.view(state.head(saved["purpose"]))
            check_version(saved, current.model_dump(mode="json") if current else None)

    result = Draft.model_validate_json(
        mutate(db, request, response, key, create, fresh)
    )
    request.state.gaps = result.gaps
    return result


@router.post(
    "/prospects/{account_id}/drafts", status_code=201, responses={200: {"model": Draft}}
)
def create_draft(
    account_id: UUID,
    body: InitialRequest | FollowRequest,
    version: Version,
    key: Key,
    db: DB,
    request: Request,
    response: Response,
) -> Draft:
    def create(state):
        follow = isinstance(body, FollowRequest)
        if follow and (not state.crm or body.opportunity_id != state.crm.row["id"]):
            raise Problem(404, "not_found", "Opportunity not found.")
        check_version(
            version, state.crm.row["version"] if follow else state.account["version"]
        )
        check_version(body.evaluation_id, state.review.id if state.review else None)
        if state.stale:
            raise Problem(412, "stale", "Refresh the review.")
        if state.role != body.role:
            raise Problem(422, "role", "Select the current target buyer role.")
        reason = follow_reason(state) if follow else state.reason
        if reason:
            return 200, Draft(
                id=state.review.id,
                evaluation_id=state.review.id,
                revision=0,
                role=state.role,
                tone=body.tone,
                status="blocked",
                purpose=body.purpose,
                opportunity_id=body.opportunity_id if follow else None,
                opportunity_version=version if follow else None,
                reason=reason,
                gaps=state.review.gaps,
            )
        if state.current(state.head(body.purpose)):
            raise Problem(409, "exists", "Revise the current draft.")
        return 201, store.generate(db, state, body.tone, body.purpose)

    return write(db, request, response, key, account_id, create)


def require_current(state, draft_id, version):
    draft = (
        state.follow if state.follow and draft_id == state.follow.id else state.latest
    )
    if not state.current(draft):
        raise Problem(412, "stale", "Refresh the review.")
    check_version((draft_id, version), (draft.id, draft.revision))
    return draft


@router.post("/drafts/{draft_id}/revisions", status_code=201)
def revise(
    draft_id: UUID,
    body: RevisionRequest,
    version: Version,
    key: Key,
    db: DB,
    request: Request,
    response: Response,
) -> Draft:
    def create(state):
        draft = require_current(state, draft_id, version)
        if body.tone == draft.tone:
            raise Problem(409, "unchanged", "Choose a different wording.")
        return 201, store.generate(db, state, body.tone, draft.purpose)

    return write(db, request, response, key, subject(db, draft_id), create)


@router.post("/drafts/{draft_id}/approve")
def confirm(
    draft_id: UUID,
    body: ConfirmDraft,
    version: Version,
    key: Key,
    db: DB,
    request: Request,
    response: Response,
) -> Draft:
    def create(state):
        draft = require_current(state, draft_id, version)
        return 200, store.approve(db, state, body, draft)

    return write(db, request, response, key, subject(db, draft_id), create)

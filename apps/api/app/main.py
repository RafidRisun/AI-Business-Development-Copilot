import json
import time
from uuid import uuid4

import httpx
import psycopg
from fastapi import FastAPI, Request, Response
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from app import index
from app.core.session import Problem, connect
from app.core.settings import settings
from app.crm.routes import router as crm
from app.discover.routes import router as discover
from app.drafts.routes import router as drafts
from app.portfolio.routes import router as portfolio
from app.prospects.routes import router
from app.prospects.signals import router as signals

app = FastAPI(title="Business Development Copilot")
app.include_router(router)
app.include_router(portfolio)
app.include_router(signals)
app.include_router(drafts)
app.include_router(crm)
app.include_router(discover)


@app.middleware("http")
async def diagnostics(request: Request, call_next):
    request.state.id = str(uuid4())
    start = time.monotonic()
    try:
        response = await call_next(request)
    except psycopg.Error:
        response = failure(request, Problem(503, "database", "Database unavailable."))
    except Exception as exc:  # noqa: BLE001 - never log request data from exceptions
        print(
            json.dumps(
                {"request_id": request.state.id, "error_type": type(exc).__name__}
            )
        )
        response = failure(
            request, Problem(500, "internal", "Could not complete the request.")
        )
    response.headers["X-Request-ID"] = request.state.id
    response.headers["Cache-Control"] = "no-store"
    route = request.scope.get("route")
    if route and route.path.startswith("/v1"):
        print(
            json.dumps(
                {
                    "route": route.path,
                    "method": request.method,
                    "status": response.status_code,
                    "request_id": request.state.id,
                    "org_id": str(settings.org_id),
                    "elapsed_ms": round((time.monotonic() - start) * 1000),
                    "gaps": getattr(request.state, "gaps", []),
                    "index_state": getattr(request.state, "index_state", None),
                    "retrieval": getattr(request.state, "retrieval", None),
                    "count": getattr(request.state, "count", None),
                }
            )
        )
    return response


@app.exception_handler(Problem)
def failure(request: Request, error: Problem):
    return JSONResponse(
        status_code=error.status,
        content={
            "request_id": request.state.id,
            "code": error.code,
            "message": error.message,
            "retryable": error.status == 503,
            "gaps": getattr(error, "gaps", []),
        },
    )


@app.exception_handler(RequestValidationError)
def invalid(request: Request, error: RequestValidationError):
    problem = Problem(422, "invalid", "Check your input.")
    problem.gaps = [
        {
            "field": str(e["loc"][1])
            if len(e["loc"]) > 1 and e["type"] != "extra_forbidden"
            else "request",
            "reason": "invalid",
        }
        for e in error.errors()[:10]
    ]
    return failure(request, problem)


@app.get("/health/live")
def live():
    return {"live": True}


@app.get("/health/ready")
def ready(response: Response):
    database = migrated = False
    try:
        with connect() as db:
            database = True
            migrated = db.execute(
                "SELECT version_num FROM alembic_version"
            ).fetchone() == {"version_num": "004_crm"}
            db.execute("SELECT set_config('app.org',%s,true)", (str(settings.org_id),))
            migrated = migrated and bool(
                db.execute(
                    "SELECT id FROM operators WHERE id=%s AND active",
                    (settings.operator_id,),
                ).fetchone()
            )
    except psycopg.Error:
        migrated = False
    if not migrated:
        response.status_code = 503
    try:
        available = httpx.get(settings.qdrant_url + "/readyz", timeout=1).is_success
    except httpx.HTTPError:
        available = False
    capability = "unavailable"
    if available:
        try:
            index.check()
            capability = "ready"
        except Problem:
            pass
    return {
        "database": database,
        "migrated": migrated,
        "qdrant": available,
        "index": capability,
        "model": "disabled",
    }

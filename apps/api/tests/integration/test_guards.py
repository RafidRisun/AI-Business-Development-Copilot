import os
from uuid import uuid4

import httpx
import psycopg
import pytest

from app.core.settings import settings
from app.main import app


@pytest.fixture
def anyio_backend():
    return "asyncio"


@pytest.fixture
async def client():
    assert settings.app_env == "test"
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app),
        base_url="http://test",
        headers={"Authorization": "Bearer " + os.environ["OPERATOR_TOKEN"]},
    ) as api:
        yield api


@pytest.mark.anyio
async def test_no_external_http_during_review(client, monkeypatch):
    def reject_network(*args, **kwargs):
        pytest.fail("Review attempted an outbound HTTP request")

    monkeypatch.setattr(httpx.HTTPTransport, "handle_request", reject_network)
    monkeypatch.setattr(
        httpx.AsyncHTTPTransport, "handle_async_request", reject_network
    )
    headers = {"Idempotency-Key": str(uuid4())}
    created = await client.post(
        "/v1/prospects", json={"website": "network-test.example"}, headers=headers
    )
    account = created.json()
    result = await client.post(
        "/v1/prospects/" + account["id"] + "/reviews",
        json={},
        headers={**headers, "If-Match": "1"},
    )
    assert result.status_code == 201 and result.json()["total"] == 0


@pytest.mark.anyio
async def test_permission_rechecked_on_write(client):
    def permission(value):
        with psycopg.connect(settings.database_url.get_secret_value()) as db:
            db.execute("SELECT set_config('app.org',%s,true)", (str(settings.org_id),))
            db.execute(
                "UPDATE operators SET can_review=%s WHERE id=%s",
                (value, settings.operator_id),
            )

    try:
        permission(False)
        result = await client.post(
            f"/v1/prospects/{uuid4()}/reviews",
            json={},
            headers={"Idempotency-Key": str(uuid4()), "If-Match": "1"},
        )
        assert result.status_code == 403
    finally:
        permission(True)


@pytest.mark.anyio
async def test_database_outage(client, monkeypatch):
    def unavailable(*args, **kwargs):
        raise psycopg.OperationalError("private diagnostic")

    monkeypatch.setattr(psycopg, "connect", unavailable)
    assert (await client.get("/health/live")).status_code == 200
    for url in ["/health/ready", "/v1/prospects"]:
        result = await client.get(url)
        assert result.status_code == 503 and "private diagnostic" not in result.text

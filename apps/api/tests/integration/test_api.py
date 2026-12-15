import os
from concurrent.futures import ThreadPoolExecutor
from uuid import uuid4

import httpx
import psycopg
import pytest

BASE = "http://127.0.0.1:8000"
AUTH = {"Authorization": "Bearer " + os.environ["OPERATOR_TOKEN"]}


@pytest.fixture
def api():
    assert os.environ["APP_ENV"] == "test"
    with httpx.Client(base_url=BASE, headers=AUTH) as client:
        yield client


def write(api, path, body, version=None, key=None):
    headers = {"Idempotency-Key": key or str(uuid4())}
    if version is not None:
        headers["If-Match"] = str(version)
    return api.request(
        "PUT" if path == "/target" else "POST", "/v1" + path, headers=headers, json=body
    )


def test_empty_profile_and_unverified_url(api):
    target = api.get("/v1/target")
    assert target.status_code == 200
    version = target.json()["version"]
    empty = write(api, "/target", {}, version)
    assert empty.status_code == 201
    assert empty.json()["regions"] == []
    host = f"{uuid4()}.example"
    created = write(
        api,
        "/prospects",
        {"website": f"https://WWW.{host.upper()}.:443/path?secret=discard"},
    )
    assert created.status_code == 201
    account = created.json()
    assert account["host"] == host and account["review"] is None
    assert "discard" not in created.text
    path = "/prospects/" + account["id"]
    key = str(uuid4())
    result = write(api, path + "/reviews", {}, account["version"], key)
    assert result.status_code == 201
    review = result.json()
    assert review["total"] == 0 and review["next_action"] == "park"
    assert review["gaps"] == ["M", "T", "P", "R"]
    assert [(f["key"], f["points"], f["refs"]) for f in review["factors"]] == [
        ("M", 0, []),
        ("T", 0, []),
        ("P", 0, []),
        ("R", 0, []),
    ]
    assert all(f["reason"] for f in review["factors"])
    assert review["model_calls"] == 0 and review["generation"] == "disabled"
    assert review["matches"] == [] and "draft" not in review
    assert write(api, path + "/reviews", {}, account["version"], key).json() == review
    assert api.get("/v1" + path).json()["review"] == review
    assert write(api, "/prospects", {"website": host}).json()["id"] == account["id"]
    assert api.get("/health/ready").json()["model"] == "disabled"


def test_identity_and_invalid_requests(api):
    assert httpx.get(BASE + "/v1/prospects").status_code == 401
    assert api.get("/v1/prospects/" + str(uuid4())).status_code == 404
    assert (
        api.post("/v1/prospects", json={"website": "test.example"}).status_code == 422
    )
    for payload in [
        {"website": "bad text"},
        {"website": 42},
        {"website": "test.example", "org_id": str(uuid4())},
    ]:
        error = write(api, "/prospects", payload)
        assert error.status_code == 422 and "request_id" in error.json()
        assert "test.example" not in error.text


def test_versions_and_receipts(api):
    key = str(uuid4())
    host = f"{uuid4()}.example"
    first = write(api, "/prospects", {"website": host}, key=key)
    assert first.status_code == 201
    assert write(api, "/prospects", {"website": host}, key=key).json() == first.json()
    assert (
        write(api, "/prospects", {"website": "other.example"}, key=key).status_code
        == 409
    )
    path = "/prospects/" + first.json()["id"] + "/reviews"
    assert write(api, path, {}, 999).status_code == 412
    assert write(api, path, {"total": 4}, 1).status_code == 422
    version = api.get("/v1/target").json()["version"]
    assert write(api, path, {}, 1).status_code == 201
    assert (
        write(
            api, "/target", {"regions": ["GB"], "buyer_role": "QA"}, version
        ).status_code
        == 201
    )
    assert write(api, "/target", {}, version).status_code == 412
    assert api.get("/v1" + path.removesuffix("/reviews")).json()["stale"] is True


def test_concurrent_host_creation(api):
    host = f"{uuid4()}.example"
    with ThreadPoolExecutor(2) as pool:
        results = list(
            pool.map(
                lambda h: write(api, "/prospects", {"website": h}),
                [host, "www." + host],
            )
        )
    assert sorted(r.status_code for r in results) == [200, 201]
    assert results[0].json()["id"] == results[1].json()["id"]


def test_rls_denies_unscoped_and_foreign_rows(api):
    account = write(api, "/prospects", {"website": f"{uuid4()}.example"}).json()
    with psycopg.connect(os.environ["DATABASE_URL"]) as db:
        assert db.execute("SELECT count(*) FROM prospects").fetchone() == (0,)
        db.execute("SELECT set_config('app.org', %s, true)", (str(uuid4()),))
        assert db.execute(
            "SELECT count(*) FROM prospects WHERE id=%s", (account["id"],)
        ).fetchone() == (0,)
        db.execute("SELECT set_config('app.org', %s, true)", (os.environ["ORG_ID"],))
        assert db.execute(
            "SELECT count(*) FROM prospects WHERE id=%s", (account["id"],)
        ).fetchone() == (1,)

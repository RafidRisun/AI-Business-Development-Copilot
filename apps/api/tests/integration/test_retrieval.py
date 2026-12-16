"""Synthetic seller and account fixtures, confined to bdtest."""

from datetime import UTC, datetime, timedelta
from uuid import uuid4

import httpx
import pytest
from fastapi.testclient import TestClient

from app.core.session import connect
from app.core.settings import settings
from app.main import app

PROOF = "We offer checkout regression testing for retailers."
TAG = "checkout_regression"
VECTORS = "http://qdrant:6333/collections/seller_knowledge_v1/points"


@pytest.fixture
def api():
    assert settings.app_env == "test"
    with TestClient(
        app,
        headers={
            "Authorization": "Bearer " + settings.operator_token.get_secret_value()
        },
    ) as client:
        client.tag = TAG + "_" + uuid4().hex[:10]
        yield client


def post(api, path, body, version=None, status=201, key=None):
    headers = {"Idempotency-Key": key or str(uuid4())}
    if version is not None:
        headers["If-Match"] = str(version)
    result = api.request(
        "PUT" if path == "/target" else "POST", "/v1" + path, json=body, headers=headers
    )
    assert result.status_code == status, result.text[:300]
    return result.json()


def upload(api, ref, text=PROOF, kind="service", status=201):
    return post(
        api,
        "/portfolio",
        {
            "title": "Synthetic QA",
            "kind": kind,
            "reference": ref,
            "publisher": "Synthetic seller",
            "text": "# Checkout\r\n\r\n" + text,
        },
        status=status,
    )


def decision(api, rev, **options):
    return post(
        api,
        "/portfolio/" + rev["id"] + "/decision",
        dict(
            action="approve",
            spans=[0],
            use_cases=[api.tag],
            region=["GB"],
            domain=["retail"],
            **options,
        ),
        rev["version"],
        200,
    )


def account(api, kind="need", age=0, **target):
    version = api.get("/v1/target").json()["version"]
    post(
        api,
        "/target",
        dict(use_cases=[api.tag], regions=["GB"], service="Checkout testing", **target),
        version,
    )
    host = str(uuid4()) + ".example"
    path = "/prospects/" + post(api, "/prospects", {"website": host})["id"]
    body = {
        "url": "https://" + host + "/news",
        "publisher": "Synthetic buyer",
        "kind": kind,
        "excerpt": "We need checkout regression testing.",
        "use_cases": [api.tag],
        "published_on": (datetime.now(UTC).date() - timedelta(days=age)).isoformat(),
    }
    signal = post(api, path + "/signals", body, 1)
    post(
        api,
        "/signals/" + signal["id"] + "/decision",
        {"action": "verify", "reason": "Checked first-party passage"},
        1,
        200,
    )
    return path


def review(api, path, status=201, key=None):
    version = api.get("/v1" + path).json()["version"]
    return post(api, path + "/reviews", {}, version, status, key)


def test_foreign_identical_phrase_is_excluded_before_fusion(api, monkeypatch):
    # Switch the trusted operator scope, never the request body.
    other = uuid4()
    with connect() as db:
        db.execute("SELECT set_config('app.org',%s,true)", (str(other),))
        db.execute(
            "INSERT INTO organizations(org_id,name) VALUES(%s,'Synthetic second seller')",
            (other,),
        )
        db.execute(
            "INSERT INTO operators(org_id,id) VALUES(%s,%s)",
            (other, settings.operator_id),
        )
        db.execute(
            "INSERT INTO targets(org_id,actor_id,version) VALUES(%s,%s,0)",
            (other, settings.operator_id),
        )
    rev = decision(api, upload(api, str(uuid4()) + ".md"))
    with monkeypatch.context() as m:
        m.setattr(settings, "org_id", other)
        assert api.get("/v1/portfolio/" + rev["id"]).status_code == 404
        path = account(api)
        assert review(api, path)["matches"] == []
        own = decision(api, upload(api, str(uuid4()) + ".md"))
        matches = review(api, path)["matches"]
        assert [p["revision_id"] for p in matches] == [own["id"]]
        assert rev["id"] not in str(matches)


def test_superseded_and_revoked_points_stay_in_store_but_never_return(api):
    ref = str(uuid4()) + ".md"
    path = account(api)
    first = decision(api, upload(api, ref))
    case = decision(
        api,
        upload(
            api,
            str(uuid4()) + ".md",
            "Synthetic Shop used our checkout testing.",
            "case_study",
        ),
    )
    key = str(uuid4())
    hits = review(api, path, key=key)["matches"]
    hit = next(m for m in hits if m["revision_id"] == first["id"])
    assert hit["excerpt"] == PROOF and hit["dense_rank"] and hit["sparse_rank"]
    assert any(
        m["revision_id"] == case["id"] and m["kind"] == "case_study" for m in hits
    )
    print("Synthetic trace", hit["chunk_id"], hit["dense_rank"], hit["sparse_rank"])
    second = decision(api, upload(api, ref, "New checkout regression testing service."))
    assert httpx.get(VECTORS + "/" + hit["chunk_id"]).status_code == 200
    assert api.get("/v1" + path).json()["stale"]
    review(api, path, 412, key)
    assert first["id"] not in str(review(api, path))
    post(
        api,
        "/portfolio/" + second["id"] + "/decision",
        {"action": "revoke", "reason": "Retired"},
        second["version"],
        200,
    )
    assert second["id"] not in str(review(api, path))


def test_upload_is_immutable_and_deduplicated(api):
    ref = str(uuid4()) + ".txt"
    original = upload(api, ref, PROOF + "\n\nPrivate notes.")
    assert upload(api, ref, PROOF + "\n\nPrivate notes.", status=200) == original
    assert len(original["chunks"]) == 2
    ready = decision(api, original)
    assert ready["index_state"] == "ready"
    payload = httpx.get(VECTORS + "/" + ready["chunks"][0]["id"]).json()["result"][
        "payload"
    ]
    assert "Private" not in str(payload)
    assert httpx.get(VECTORS + "/" + ready["chunks"][1]["id"]).status_code == 404
    assert ready["chunks"][0]["start"] == 12
    post(api, "/portfolio/" + original["id"] + "/reindex", {}, 1, 412)


def test_failed_index_and_offline_review_are_not_gaps(api, monkeypatch):
    path = account(api)
    pending = upload(api, str(uuid4()) + ".md")
    with monkeypatch.context() as m:
        m.setattr(settings, "qdrant_url", "http://127.0.0.1:1")
        failed = decision(api, pending)
        assert failed["index_state"] == "failed"
    assert review(api, path, 503)["retryable"]
    fixed = post(
        api, "/portfolio/" + failed["id"] + "/reindex", {}, failed["version"], 200
    )
    assert fixed["index_state"] == "ready"
    with monkeypatch.context() as m:
        m.setattr(settings, "qdrant_url", "http://127.0.0.1:1")
        assert review(api, path, 503)["retryable"]
        assert api.get("/v1" + path).json()["review"] is None
    assert review(api, path)["matches"]


def test_filter_both_branches_and_exclude_old_events(api, monkeypatch):
    decision(api, upload(api, str(uuid4()) + ".md"))
    path = account(api, required_technologies=["unknown_platform"])
    original = httpx.Client.send
    queries = []

    def inspect(self, request, **kw):
        import json

        if request.url.path.endswith("/points/query"):
            queries.append(json.loads(request.content))
        return original(self, request, **kw)

    monkeypatch.setattr(httpx.Client, "send", inspect)
    assert review(api, path)["matches"] == []
    assert {q["using"] for q in queries} == {"dense", "sparse"}
    assert queries[0]["filter"] == queries[1]["filter"]
    for name in (
        "tenant_or_org_id",
        "revision_id",
        "permission",
        "status",
        "use_cases",
        "region",
        "expires_at",
        "tech_stack",
        "recency",
        "evidence_type",
    ):
        assert "metadata." + name in str(queries[0]["filter"])
    queries.clear()
    assert review(api, account(api, "event", 91))["matches"] == []
    assert not queries


def test_manual_verification_subject_and_dispute(api):
    path = account(api)
    signal = api.get("/v1" + path + "/signals").json()[0]
    post(
        api,
        "/signals/" + signal["id"] + "/decision",
        {"action": "dispute", "reason": "Conflicting report"},
        signal["version"],
        200,
    )
    assert review(api, path)["matches"] == []
    host = "wrong.example"
    pending = post(
        api,
        path + "/signals",
        {
            "kind": "need",
            "publisher": "Synthetic seller",
            "url": "https://" + host,
            "excerpt": "Another party.",
            "use_cases": [api.tag],
        },
        api.get("/v1" + path).json()["version"],
    )
    post(
        api,
        "/signals/" + pending["id"] + "/decision",
        {"action": "verify", "reason": "Third party"},
        1,
        422,
    )


def test_expiry_and_invalid_sources(api):
    for text in ["binary\x00", "a" * 1048577]:
        upload(api, str(uuid4()) + ".md", text, status=422)
    rev = upload(api, str(uuid4()) + ".txt", "😀 Scope 12 kg\n\n" + "checkout " * 450)
    assert rev["chunks"][0]["end"] == 25
    assert rev["chunks"][1]["oversized"]
    body = {
        "action": "approve",
        "spans": [1],
        "use_cases": [api.tag],
        "region": ["global"],
    }
    post(api, "/portfolio/" + rev["id"] + "/decision", body, 1, 422)
    post(
        api,
        "/portfolio/" + rev["id"] + "/decision",
        {**body, "spans": [0], "expires_at": "2001-01-01T00:00:00Z"},
        1,
        422,
    )


def test_corrupt_search_point_requires_repair(api):
    ready = decision(api, upload(api, str(uuid4()) + ".md"))
    path = account(api)
    point = ready["chunks"][0]["id"]
    httpx.post(
        VECTORS + "/payload?wait=true",
        json={"points": [point], "payload": {"page_content": "Unsupported claim"}},
    ).raise_for_status()
    try:
        assert review(api, path, 503)["code"] == "index_unavailable"
    finally:
        post(api, "/portfolio/" + ready["id"] + "/reindex", {}, ready["version"], 200)
    assert review(api, path)["matches"]


def test_outage_invalidates_previous_matches_and_recovery_clears_status(
    api, monkeypatch
):
    path = account(api)
    decision(api, upload(api, str(uuid4()) + ".md"))
    first = review(api, path)
    assert first["matches"]
    with monkeypatch.context() as m:
        m.setattr(settings, "qdrant_url", "http://127.0.0.1:1")
        review(api, path, 503)
    historical = api.get("/v1" + path).json()
    assert historical["stale"] and historical["review"]["matches"] == []
    assert historical["review"]["id"] == first["id"]
    assert review(api, path)["matches"]
    assert not api.get("/v1" + path).json()["stale"]


def test_dropped_sparse_vector_is_operational_failure(api):
    path = account(api)
    ready = decision(api, upload(api, str(uuid4()) + ".md"))
    point = ready["chunks"][0]["id"]
    httpx.post(
        VECTORS + "/vectors/delete?wait=true",
        json={"points": [point], "vector": ["sparse"]},
    ).raise_for_status()
    try:
        review(api, path, 503)
    finally:
        post(api, "/portfolio/" + ready["id"] + "/reindex", {}, ready["version"], 200)


def test_no_permission_to_decide_or_reindex(api):
    pending = upload(api, str(uuid4()) + ".md")

    def set_permission(value):
        with connect() as db:
            db.execute("SELECT set_config('app.org',%s,true)", (str(settings.org_id),))
            db.execute(
                "UPDATE operators SET can_review=%s WHERE id=%s",
                (value, settings.operator_id),
            )

    try:
        set_permission(False)
        path = "/portfolio/" + pending["id"]
        post(
            api,
            path + "/decision",
            {
                "action": "approve",
                "spans": [0],
                "region": ["global"],
                "use_cases": [api.tag],
            },
            1,
            403,
        )
        post(api, path + "/reindex", {}, 1, 403)
    finally:
        set_permission(True)


def test_exact_day_90_global_case_and_required_taxonomy(api):
    path = account(
        api,
        "event",
        90,
        required_domains=["retail"],
        required_technologies=["web", "mobile"],
    )
    for domain, region, tech in [
        ("retail", "US", ["web", "mobile"]),
        ("logistics", "GB", ["web", "mobile"]),
        ("retail", "GB", ["web"]),
        ("retail", "global", ["web", "mobile"]),
    ]:
        rev = upload(
            api,
            str(uuid4()) + ".md",
            "Synthetic buyer tested checkout on web and mobile.",
            "case_study",
        )
        post(
            api,
            "/portfolio/" + rev["id"] + "/decision",
            {
                "action": "approve",
                "spans": [0],
                "domain": [domain],
                "region": [region],
                "tech_stack": tech,
                "use_cases": [api.tag],
            },
            1,
            200,
        )
    pairs = review(api, path)["matches"]
    assert [(pair["revision_id"], pair["relation"]) for pair in pairs] == [
        (rev["id"], "possible_application")
    ]


def test_permission_removed_during_search_discards_result(api, monkeypatch):
    path = account(api)
    decision(api, upload(api, str(uuid4()) + ".md"))
    send = httpx.Client.send

    def permission(value):
        with connect() as db:
            db.execute("SELECT set_config('app.org',%s,true)", (str(settings.org_id),))
            db.execute(
                "UPDATE operators SET can_review=%s WHERE id=%s",
                (value, settings.operator_id),
            )

    def revoke(self, request, **kw):
        result = send(self, request, **kw)
        if request.url.path.endswith("/points/query"):
            permission(False)
        return result

    monkeypatch.setattr(httpx.Client, "send", revoke)
    try:
        review(api, path, 403)
        assert api.get("/v1" + path).json()["review"] is None
    finally:
        permission(True)


def test_chunk_boundaries_table_headers_and_exact_whitespace(api):
    text = "  Inclusive terms  \n\n## Metrics\n| Value | Date |\n| --- | --- |\n| 35 kg | May |"
    rev = upload(api, str(uuid4()) + ".md", text)
    first, row = rev["chunks"]
    assert first["excerpt"] == "  Inclusive terms"
    assert row["section"] == "Checkout / Metrics / | Value | Date |"
    assert row["excerpt"] == "| 35 kg | May |"
    assert ("# Checkout\n\n" + text)[row["start"] : row["end"]] == row["excerpt"]

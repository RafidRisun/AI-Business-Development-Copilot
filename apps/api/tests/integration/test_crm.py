"""Day 5 scenarios over real PostgreSQL, real retrieval and isolated accounts."""

import csv
import io
import json
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime, timedelta
from uuid import uuid4

from test_drafts import approve, prepare
from test_retrieval import GOLD, new_org, post, review, seed_case

from app.core.session import connect
from app.core.settings import settings

TASK = {"owner": "QA East", "next_action": "Check agenda", "due_on": "2026-01-01"}
ROOT = "/opportunities"


def get(api, path):
    result = api.get("/v1" + path)
    assert result.status_code == 200, result.text[:200]
    return result.json()


def create(path):
    return dict(prospect_id=path.split("/")[-1], confirmed=True, **TASK)


def move(api, url, item, stage, status=201, **extra):
    return post(
        api,
        url + "/transitions",
        dict(stage=stage, reason="Reviewed evidence", confirmed=True, **extra),
        item["version"],
        status,
    )


def log(api, url, item, outcome, status=201, **extra):
    data = {
        "outcome": outcome,
        "channel": "email",
        "direction": "outbound" if outcome == "contact" else "inbound",
        "note": "Private synthetic note",
        "verified": True,
        "occurred_at": datetime.now(UTC).isoformat(),
    }
    return post(api, url + "/interactions", {**data, **extra}, item["version"], status)


def setup(api, mp, case="G02"):
    path, _, _, source = seed_case(api, mp, {**GOLD["cases"][1], "id": case})
    body, v = prepare(api, path)
    item = post(api, ROOT, create(path))
    assert item["stage"] == "research" and item["score"] == 4
    url = ROOT + "/" + item["id"]
    return path, url, item, body, v, source


def follow(api, path, item, body, status=201, key=None):
    data = {**body, "purpose": "follow_up", "opportunity_id": item["id"]}
    return post(api, path + "/drafts", data, item["version"], status, key)


def contacted(api, mp, case="G02"):
    path, url, item, body, v, source = setup(api, mp, case)
    item = move(api, url, item, "qualified")
    move(api, url, item, "contacted", 409)
    draft = post(api, path + "/drafts", body, v)
    log(api, url, item, "contact", 409, draft_id=draft["id"])
    approve(api, draft)
    move(api, url, item, "contacted", 409)
    assert not follow(api, path, item, body, 200)["copy"]
    item = log(api, url, item, "contact", draft_id=draft["id"])
    item = move(api, url, item, "contacted")
    return path, url, item, body, draft, source


def test_creations_versions_and_transition_race(api, monkeypatch):
    path, _, _, _ = seed_case(api, monkeypatch, GOLD["cases"][1])
    review(api, path)

    def race(endpoint, data, version=None):
        def send(_):
            headers = {"Idempotency-Key": str(uuid4())}
            if version:
                headers["If-Match"] = str(version)
            return api.post("/v1" + endpoint, json=data, headers=headers)

        with ThreadPoolExecutor(2) as pool:
            return sorted(pool.map(send, range(2)), key=lambda r: r.status_code)

    a, b = race(ROOT, create(path))
    assert [a.status_code, b.status_code] == [200, 201] and a.json() == b.json()
    url = ROOT + "/" + a.json()["id"]
    assert len(get(api, ROOT)["items"]) == 1
    post(api, ROOT, {**create(path), "owner": "Other"}, status=409)
    change = {"stage": "qualified", "confirmed": True, "reason": "All factors checked"}
    post(api, url + "/transitions", {**change, "confirmed": False}, 1, 422)
    a, b = race(url + "/transitions", change, 1)
    assert [a.status_code, b.status_code] == [201, 412]
    detail = get(api, url)
    assert [e["stage"] for e in detail["changes"]] == ["research", "qualified"]
    assert detail["changes"][-1]["evaluation_id"] == detail["evaluation_id"]
    key = str(uuid4())
    park = {**change, "stage": "parked"}
    result = post(api, url + "/transitions", park, 2, 201, key)
    assert result == post(api, url + "/transitions", park, 2, 201, key)
    post(api, url + "/transitions", change, 2, 409, key)
    assert result["due_status"] == "paused" and len(get(api, url)["changes"]) == 3
    move(api, url, result, "research", 422)
    reopened = move(
        api, url, result, "research", next_action="Recheck", due_on="2027-02-01"
    )
    assert reopened["version"] == 4
    headers = {"Idempotency-Key": str(uuid4()), "If-Match": "3"}
    assert (
        api.patch("/v1" + url, headers=headers, json={"owner": "Other"}).status_code
        == 412
    )
    headers["If-Match"] = "4"
    assert (
        api.patch("/v1" + url, headers=headers, json={"stage": "qualified"}).status_code
        == 422
    )
    assert (
        api.patch("/v1" + url, headers=headers, json={"owner": "New"}).json()["version"]
        == 5
    )
    assert (
        api.patch("/v1" + url, headers=headers, json={"owner": "New"}).json()["version"]
        == 5
    )
    monkeypatch.setattr(settings, "org_id", new_org())
    assert api.get("/v1" + url).status_code == 404 and get(api, ROOT)["items"] == []
    move(api, url, reopened, "parked", 404)
    assert "g02.example" not in api.get("/v1/pipeline.csv").text


def test_g02(api, monkeypatch):
    path, url, item, body, _, _ = contacted(api, monkeypatch)
    move(api, url, item, "discovery", 409)
    log(api, url, item, "agreed", 422, verified=False)
    log(api, url, item, "agreed", 422, direction="outbound")
    log(api, url, item, "agreed", 422, occurred_at="2099-02-01T00:00:00Z")
    item = log(api, url, item, "receipt")
    move(api, url, item, "discovery", 409)
    item = log(api, url, item, "agreed")
    key = str(uuid4())
    draft = follow(api, path, item, body, key=key)
    assert draft == follow(api, path, item, body, key=key)
    assert draft["follow_up"]["proposed_stage"] == "discovery"
    assert len(draft["copy"]["body"].split()) <= 90 and draft["task"]["total"] <= 4800
    assert not draft["task"]["invoked"]
    assert approve(api, draft)["status"] == "approved"
    assert get(api, url)["stage"] == "contacted"
    assert move(api, url, item, "discovery")["stage"] == "discovery"
    assert not get(api, "/drafts/" + draft["id"])["copy"]
    approve(api, draft, 412)
    assert move(api, url, get(api, url), "parked")["due_status"] == "paused"


def test_g10(api, monkeypatch):
    path, url, item, body, draft, _ = contacted(api, monkeypatch, "G10")
    item = log(api, url, item, "agreed")
    pending = follow(api, path, item, body)
    item = log(api, url, item, "opt_out")
    assert item["suppressed"] and item["score"] == 4 and item["due_status"] == "paused"
    assert (
        get(api, path)["review"]["total"] == 4
        and get(api, "/prospects")[0]["rank"] is None
    )
    assert follow(api, path, item, body, 200)["reason"] == "suppressed"
    approve(api, pending, 412)
    approve(api, draft, 412)
    move(api, url, item, "discovery", 409)
    item = move(api, url, item, "parked")
    item = move(
        api, url, item, "research", next_action="Check policy", due_on="2027-01-02"
    )
    move(api, url, item, "qualified", 409)
    events = get(api, url)["interactions"]
    assert len(events) == 3
    item = log(
        api,
        url,
        item,
        "reply",
        corrects_id=events[-1]["id"],
        correction_reason="Verified misclassification",
    )
    assert not item["suppressed"]
    log(
        api,
        url,
        item,
        "reply",
        409,
        corrects_id=events[-1]["id"],
        correction_reason="Duplicate",
    )
    with connect() as db:
        db.execute("SELECT set_config('app.org',%s,true)", (str(settings.org_id),))
        assert db.execute("DELETE FROM interactions").rowcount == 0
        assert db.execute("UPDATE stage_changes SET reason='forged'").rowcount == 0


def test_defer_conflict_and_corrections(api, monkeypatch):
    path, url, item, body, _, source = contacted(api, monkeypatch)
    future = (datetime.now(UTC) + timedelta(days=31)).date().isoformat()
    item = log(api, url, item, "deferred", resume_on=future)
    assert follow(api, path, item, body, 200)["reason"] == "deferred"
    assert get(api, path + "/drafts")["reason"] == "deferred"
    original = get(api, url)["interactions"][-1]
    item = log(
        api,
        url,
        item,
        "objection",
        corrects_id=original["id"],
        correction_reason="Verified scope concern",
    )
    for _ in range(4):
        item = log(api, url, item, "reply")
    draft = follow(api, path, item, body)
    assert len(draft["follow_up"]["objections"]) == 1
    assert original["id"] not in draft["task"]["included"]
    item = log(api, url, item, "conflict")
    assert not follow(api, path, item, body, 200)["copy"]
    approve(api, draft, 412)
    item = log(
        api,
        url,
        item,
        "meeting_confirmed",
        channel="meeting",
        corrects_id=get(api, url)["interactions"][-1]["id"],
        correction_reason="Checked invitation",
    )
    assert move(api, url, item, "discovery")["stage"] == "discovery"
    post(
        api,
        "/portfolio/" + source["id"] + "/decision",
        {"action": "revoke", "reason": "Withdraw"},
        source["version"],
        200,
    )
    follow(api, path, get(api, url), body, 412)
    assert get(api, url)["score_status"] == "stale" and not get(api, url)["score"]
    assert "stale" in api.get("/v1/pipeline.csv").text


def test_filtered_export_and_gates(api, monkeypatch):
    path, url, item, body, v, _ = setup(api, monkeypatch)
    other = post(api, "/prospects", {"website": "other.example"})
    row = post(api, ROOT, {**create("/prospects/" + other["id"]), "owner": "Other"})
    move(api, ROOT + "/" + row["id"], row, "qualified", 409)
    move(api, url, item, "discovery", 409)
    item = log(api, url, item, "reply")
    headers = {"Idempotency-Key": str(uuid4()), "If-Match": str(item["version"])}
    assert (
        api.patch(
            "/v1" + url, headers=headers, json={"next_action": ' =SUM(1,2) "ঢাকা"'}
        ).status_code
        == 200
    )
    filters = "?stage=research&owner=QA%20East&due=overdue"
    board = get(api, ROOT + filters)
    rows = list(
        csv.DictReader(
            io.StringIO(
                api.get("/v1/pipeline.csv" + filters).content.decode("utf-8-sig")
            )
        )
    )
    assert (
        [r["host"] for r in rows]
        == [i["host"] for i in board["items"]]
        == ["g02.example"]
    )
    assert rows[0]["next_action"] == '\'=SUM(1,2) "ঢাকা"'
    assert "https://g02.example" in rows[0]["evidence_urls"] and "Private" not in str(
        rows
    )
    move(api, url, get(api, url), "parked")
    assert post(api, path + "/drafts", body, v, 200)["reason"] == "parked"


def test_follow_replay_and_stale_approval(api, monkeypatch):
    path, url, item, body, initial, _ = contacted(api, monkeypatch)
    from app.ai import follow_up

    def provider(prompt):
        data = json.loads(prompt)
        assert "Private" not in prompt and data["state"]["stage"] == "contacted"
        return json.dumps(output)

    draft = follow(api, path, item, body)
    output = {
        "task": "follow_up",
        "schema_version": "v1",
        "status": "ok",
        "result": draft["follow_up"],
        "gaps": [],
    }
    monkeypatch.setattr(follow_up, "provider", provider)
    item = log(api, url, item, "reply")
    follow(api, path, item, body, 503)
    selected = output["result"]
    selected.update(
        response="acknowledge",
        latest={"kind": "interaction", "id": get(api, url)["interactions"][-1]["id"]},
    )
    for error in (
        {"proof": {"kind": "proof", "id": str(uuid4())}},
        {"proposed_stage": "discovery"},
        {"send": True},
    ):
        output["result"] = {**selected, **error}
        assert follow(api, path, item, body, 503)["code"] == "invalid"
    output["result"] = selected
    result = follow(api, path, item, body)
    assert result["task"]["invoked"] and result["task"]["status"] == "ok"
    monkeypatch.setattr(follow_up, "provider", None)
    post(
        api,
        "/drafts/" + initial["id"] + "/revisions",
        {"tone": "consultative"},
        initial["revision"],
    )
    assert follow(api, path, item, body, 200)["reason"] == "approval"
    approve(api, result, 412)
    item = move(api, url, item, "parked")
    assert not get(api, "/drafts/" + initial["id"])["copy"]


def test_correction_and_contact_citation(api, monkeypatch):
    path, url, item, body, _, _ = contacted(api, monkeypatch)
    item = log(api, url, item, "agreed")
    contact, agreement = get(api, url)["interactions"]
    item = log(
        api,
        url,
        item,
        "receipt",
        corrects_id=agreement["id"],
        correction_reason="Receipt only",
    )
    move(api, url, item, "discovery", 409)
    draft = follow(api, path, item, body)
    assert draft["copy"]["claims"]["opening"] == [
        {"kind": "interaction", "id": contact["id"]}
    ]
    assert not draft["follow_up"]["proposed_stage"]
    item = log(
        api,
        url,
        item,
        "note",
        corrects_id=contact["id"],
        correction_reason="No contact",
    )
    assert follow(api, path, item, body, 200)["reason"] == "contact"
    approve(api, draft, 412)


def test_unresolved_objection_after_agreement(api, monkeypatch):
    _, url, item, _, _, _ = contacted(api, monkeypatch)
    item = log(api, url, item, "agreed")
    item = log(api, url, item, "objection")
    move(api, url, item, "discovery", 409)


def test_park_and_denied_reviewer(api, monkeypatch):
    _, url, item, _, _, _ = setup(api, monkeypatch)
    item = move(api, url, item, "qualified")
    item = move(api, url, item, "parked")
    with connect() as db:
        db.execute("SELECT set_config('app.org',%s,true)", (str(settings.org_id),))
        db.execute("UPDATE operators SET can_review=false")
    log(api, url, item, "note", 403)
    move(api, url, item, "research", 403, next_action="Check", due_on="2027-05-01")
    assert api.get("/v1" + url, headers={"Authorization": ""}).status_code == 401


def test_follow_revision_and_latest_outbound(api, monkeypatch):
    path, url, item, body, _, _ = contacted(api, monkeypatch)
    first = follow(api, path, item, body)
    revised = post(
        api,
        "/drafts/" + first["id"] + "/revisions",
        {"tone": "consultative"},
        first["revision"],
    )
    approve(api, first, 412)
    approve(api, revised)
    item = log(api, url, item, "contact", draft_id=revised["id"])
    assert not get(api, "/drafts/" + revised["id"])["copy"]
    latest = get(api, url)["interactions"][-1]
    draft = follow(api, path, item, body)
    assert draft["copy"]["claims"]["opening"][0]["id"] == latest["id"]


def test_deferral_boundary_and_multiple_opt_outs(api, monkeypatch):
    path, url, item, body, _, _ = contacted(api, monkeypatch)
    log(api, url, item, "deferred", 422, resume_on="2000-01-01")
    today = get(api, ROOT)["today"]
    item = log(api, url, item, "deferred", resume_on=today)
    assert "as requested" in follow(api, path, item, body)["copy"]["body"]
    item = log(api, url, item, "opt_out")
    item = log(api, url, item, "opt_out")
    latest = get(api, url)["interactions"][-1]
    item = log(
        api, url, item, "reply", corrects_id=latest["id"], correction_reason="Duplicate"
    )
    assert (
        item["suppressed"]
        and follow(api, path, item, body, 200)["reason"] == "suppressed"
    )


def test_mandatory_objections_overflow_and_missing_proof(api, monkeypatch):
    path, url, item, body, _, _ = contacted(api, monkeypatch)
    for _ in range(10):
        item = log(api, url, item, "objection")
    assert follow(api, path, item, body, 503)["code"] == "context_overflow"
    assert get(api, url)["follow"] is None
    path, _, _, _ = seed_case(api, monkeypatch, GOLD["cases"][5])
    body, _ = prepare(api, path)
    item = post(api, ROOT, create(path))
    assert follow(api, path, item, body, 200)["reason"] == "missing_evidence"

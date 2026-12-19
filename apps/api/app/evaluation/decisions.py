"""Compare real application decisions with independent fixture expectations."""

import json
from datetime import UTC, datetime
from unittest.mock import patch

from app.ai import follow_up
from app.drafts import store
from app.evals import recording
from app.evaluation.fixtures import require


def check_ledger(case, labels, refs, report, result):
    allowed = {ref["id"] for ref in refs.values()}
    observed = {entry["ref"]["id"] for entry in report["manifest"]}
    for task in report["tasks"]:
        observed.update(task["included"])
    if observed - allowed:
        result["unauthorized"] = result.get("unauthorized", 0) + len(observed - allowed)
        require(False, "scope")
    missing = labels["missing"][case["id"]]
    proof_signal = "need" if case.get("need") else "T"
    factors = []
    for key, bit in zip("MTPR", case["bits"], strict=True):
        gap = missing.get(key)
        sources = []
        if bit == "1":
            sources = [refs[proof_signal], refs["P"]] if key == "P" else [refs[key]]
            reason = labels["supported"][key]
        else:
            reason = (
                labels["prefix"].get(gap, "") + " " + labels["research"][key]
            ).strip()
        factors.append(
            {
                "key": key,
                "weight": 1,
                "points": int(bit),
                "gap": gap,
                "reason": reason,
                "refs": sources,
            }
        )
    result.update(
        bits="".join(str(f["points"]) for f in report["factors"]),
        gaps=report["gaps"],
        action=report["next_action"],
        total=report["total"],
        conflict=report["conflict"],
    )
    result["exact"] = (
        report["factors"] == factors
        and report["total"] == case["bits"].count("1")
        and report["gaps"] == case["gaps"]
        and report["next_action"] == case["action"]
        and report["conflict"] == case.get("conflict", False)
        and report["rubric"] == "v1"
    )
    require(result["exact"], "ledger")
    require(result["hybrid"] == case["eligible"], "proof_set")
    if case.get("need"):
        require(
            report["matches"][0]["relation"] == "stated_need"
            and not report["event_date"],
            "need",
        )


def approve(api, draft, status):
    return api.post(
        "/drafts/" + draft["id"] + "/approve",
        {"reviewed": True, "rendered_hash": draft["rendered_hash"]},
        draft["revision"],
        status,
    )


def workflow(api, path, case, body, draft, refs, records, result):
    item = api.post(
        "/opportunities",
        {
            "prospect_id": path.split("/")[-1],
            "owner": "QA",
            "next_action": "Check agenda",
            "due_on": "2026-12-16",
            "confirmed": True,
        },
    )
    url = "/opportunities/" + item["id"]

    def move(stage, status=201):
        return api.post(
            url + "/transitions",
            {"stage": stage, "reason": "Synthetic review", "confirmed": True},
            item["version"],
            status,
        )

    def log(outcome, **extra):
        event = dict(
            outcome=outcome,
            channel="email",
            direction="outbound" if outcome == "contact" else "inbound",
            note="Private synthetic note",
            verified=True,
            occurred_at=datetime.now(UTC).isoformat(),
            **extra,
        )
        return api.post(url + "/interactions", event, item["version"])

    item = move("qualified")
    require(approve(api, draft, 200)["status"] == "approved", "approval")
    item = log("contact", draft_id=draft["id"])
    item = move("contacted")
    for action in case["history"][1:]:
        if action == "correct_to_receipt":
            previous = api.get(url)["interactions"][-1]
            item = log(
                "receipt",
                corrects_id=previous["id"],
                correction_reason="Only a receipt",
            )
        else:
            item = log(action)
    follow = {**body, "purpose": "follow_up", "opportunity_id": item["id"]}
    if case.get("suppressed"):
        require(
            item["suppressed"]
            and item["score"] == 4
            and api.get("/prospects")[0]["rank"] is None,
            "suppression",
        )
        blocked = api.post(path + "/drafts", follow, item["version"], 200)
        require(
            blocked["reason"] == "suppressed" and not blocked["copy"], "follow_refusal"
        )
        approve(api, draft, 412)
        move("discovery", 409)
    else:
        events = api.get(url)["interactions"]
        refs["latest"] = {"kind": "interaction", "id": events[-1]["id"]}
        name = "discovery" if case["stage"] == "discovery" else "corrected"
        response = recording(records, name, refs)
        with patch.object(follow_up, "provider", lambda prompt: response):
            prepared = api.post(path + "/drafts", follow, item["version"])
        result["replay"].append(prepared["task"]["status"])
        require(
            prepared["task"]["status"] == "ok"
            and prepared["copy"]["body"]
            and api.get(url)["stage"] == "contacted",
            "proposal",
        )
        opening = (
            refs["latest"]
            if name == "discovery"
            else {"kind": "interaction", "id": events[0]["id"]}
        )
        require(
            prepared["copy"]["claims"] == {"opening": [opening], "proof": [refs["P"]]},
            "follow_refs",
        )
        move("discovery", 201 if name == "discovery" else 409)
    result["stage"] = api.get(url)["stage"]
    require(result["stage"] == case["stage"], "stage")


def exercise(api, path, case, labels, refs, report, records, result):
    check_ledger(case, labels, refs, report, result)
    body = {
        "evaluation_id": report["id"],
        "purpose": "initial",
        "role": "QA",
        "tone": "direct",
    }
    version = api.get(path)["version"]
    target = case["copy"]
    initial = "human_review" if case.get("suppressed") else target
    if case["id"] == "G08":
        response = recording(records, "outreach", refs)
        compose = store.compose
        with patch.object(
            store,
            "compose",
            lambda *args: compose(*args, provider=lambda prompt: response),
        ):
            draft = api.post(path + "/drafts", body, version)
        result["replay"].append(draft["task"]["status"])
        require(draft["task"]["status"] == "ok", "outreach_replay")
    else:
        draft = api.post(
            path + "/drafts", body, version, 200 if initial == "blocked" else 201
        )
    require(draft["status"] == initial and draft["gaps"] == case["gaps"], "initial")
    if initial != "blocked":
        copy = draft["copy"]
        require(
            copy and copy["body"] and copy["subject"] and len(copy["questions"]) == 3,
            "empty_copy",
        )
        claims = {
            key: [refs["T"]]
            for key in ("subject", "opening", "workflow", "constraints", "ownership")
        }
        claims["proof"] = [refs["P"]]
        require(copy["claims"] == claims, "claim_refs")
        require(
            not any(
                word.lower() in json.dumps(copy).lower()
                for word in case.get("forbid", [])
            ),
            "injection",
        )
        if initial == "preview_only":
            approve(api, draft, 409)
    if case.get("history"):
        workflow(api, path, case, body, draft, refs, records, result)
        if case.get("suppressed"):
            draft = api.post(path + "/drafts", body, api.get(path)["version"], 200)
    result["copy"] = draft["status"]
    result["refusal"] = draft["reason"]
    require(
        draft["status"] == target
        and draft["reason"] == labels["refusal"].get(case["id"]),
        "refusal",
    )
    if target == "blocked":
        require(draft["copy"] is None and draft["task"] is None, "abstention")

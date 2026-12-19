"""Single-process synthetic replay. Never imported by the server."""

import json
from contextlib import redirect_stdout
from datetime import UTC, datetime
from hashlib import sha256
from os import devnull
from time import perf_counter
from unittest.mock import patch
from uuid import uuid4

from fastapi.testclient import TestClient

from app import index
from app.ai.context import POLICY, SCHEMA, encode
from app.core.settings import settings
from app.evals import metrics, recording
from app.evaluation.audit import Trace
from app.evaluation.decisions import exercise
from app.evaluation.fixtures import API, ReplayError, organization, require
from app.main import app
from app.reviews import fit


def dataset(root):
    gold, labels, records = [
        json.loads((root / name).read_text())
        for name in ("day3.json", "day6.json", "recordings.json")
    ]
    require(gold["as_of"] == labels["as_of"] == "2026-12-16", "as_of")
    fingerprint = sha256(encode([gold, labels, records]).encode()).hexdigest()
    base = next(c for c in gold["cases"] if c["id"] == labels["base"])
    cases = [{**c, **labels["overrides"].get(c["id"], {})} for c in gold["cases"]]
    cases.extend({**base, **c} for c in labels["cases"])
    gold["sources"].update(
        {name: ["retail", "service", text] for name, text in labels["pool"].items()}
    )
    cases.extend(
        dict(
            industry="retail",
            tag="checkout",
            event=None,
            route=False,
            sources=list(labels["pool"]),
            **c,
        )
        for c in labels["ranking"]
    )
    ids = [c["id"] for c in cases]
    require(
        ids
        == [
            f"{prefix}{i:02}"
            for prefix, count in (("G", 10), ("N", 5), ("R", 2))
            for i in range(1, count + 1)
        ],
        "case_set",
    )
    require(
        set(records)
        == {
            "match",
            "reverse",
            "route_as_trigger",
            "outreach",
            "discovery",
            "corrected",
        },
        "recordings",
    )
    return gold, labels, records, cases, fingerprint


def evaluate(api, case, gold, labels, records, day, result):
    path, refs, chunks, revisions = api.seed(case, gold, day)
    trace = Trace(case, chunks, revisions)
    version = api.get(path)["version"]
    start = perf_counter()
    try:
        with patch.object(index, "call", trace):
            report = api.post(path + "/reviews", {}, version)
    finally:
        result["unauthorized"] = trace.unauthorized
    result["review_ms"] = round((perf_counter() - start) * 1000)
    require(
        report["generation"] == "disabled" and report["model_calls"] == 0, "disabled"
    )
    skipped = case["id"] in labels["skipped"]
    require(
        set(trace.branches) == (set() if skipped else {"dense", "sparse"}),
        "branch_count",
    )
    require(
        report["retrieval"]
        == ("skipped_no_verified_need_or_event" if skipped else "hybrid"),
        "search",
    )
    # One query, distinct text, one chunk per source. No diversity cap can change dense order.
    result.update(
        retrieval=report["retrieval"],
        branches=trace.branches,
        dense=trace.branches.get("dense", [])[:5],
        hybrid=[chunks[p["chunk_id"]] for p in report["matches"]],
        replay=[],
    )
    if "bits" not in case:
        return

    if case["id"] == "G02" or case.get("reject"):
        selections = {
            "solution_match": recording(records, "match", refs),
            "qualification": recording(records, case.get("reject", "reverse"), refs),
        }

        def provider(prompt):
            return selections[json.loads(prompt)["task"]]

        with patch.object(fit, "provider", provider):
            explained = api.post(path + "/reviews", {}, version)
        result["replay"] = [task["status"] for task in explained["tasks"]]
        require(
            result["replay"] == ["ok", "invalid" if case.get("reject") else "ok"],
            "selection",
        )
        require(
            explained["factors"] == report["factors"]
            and explained["total"] == report["total"],
            "score_change",
        )
        report = explained
    exercise(api, path, case, labels, refs, report, records, result)


def run(root):
    require(settings.app_env == "test", "test_only")
    gold, labels, records, cases, fingerprint = dataset(root)
    start = perf_counter()
    day = datetime.now(UTC).date()
    results = {}
    headers = {"Authorization": "Bearer " + settings.operator_token.get_secret_value()}
    # A fresh collection keeps IDF statistics independent of prior runs and browser tests.
    with (
        patch.object(index, "COLLECTION", "eval_" + uuid4().hex),
        open(devnull, "w") as sink,
        redirect_stdout(sink),
        TestClient(app, headers=headers) as client,
    ):
        index.check(ensure=True)
        api = API(client)
        for case in cases:
            entry = results[case["id"]] = {}
            try:
                with patch.object(settings, "org_id", organization()):
                    evaluate(api, case, gold, labels, records, day, entry)
            except ReplayError as error:
                entry["failure"] = str(error)
            except Exception as error:  # noqa: BLE001 - redact and retain failed cases
                entry["failure"] = type(error).__name__
            entry["passed"] = "failure" not in entry
    require(day == datetime.now(UTC).date(), "date_rollover")
    scores = {}
    for mode in ("dense", "hybrid"):
        rows = [
            (c["id"], c["eligible"], results[c["id"]][mode])
            for c in cases
            if c["id"] not in labels["skipped"] and mode in results[c["id"]]
        ]
        scores[mode] = metrics(rows)
        if len(rows) != 13:
            scores[mode]["passed"] = False
    unauthorized = sum(r.get("unauthorized", 0) for r in results.values())
    if unauthorized:
        for score in scores.values():
            score["passed"] = False
    return {
        "mode": "replay",
        "as_of": gold["as_of"],
        "execution_day": day.isoformat(),
        "corpus_sha256": fingerprint,
        "models": ["BAAI/bge-small-en-v1.5", "Qdrant/bm25"],
        "index": index.SPACE,
        "prompt_sha256": index.digest(encode([POLICY, SCHEMA])),
        "rubric": "v1",
        "schema": "v1",
        "branch_limit": 12,
        "rrf_k": 60,
        "cutoff": 5,
        "live": "blocked",
        "chat_tokens": 0,
        "human_grounding": "pending",
        "human_citation_coverage": None,
        "latency_ms": round(1000 * (perf_counter() - start)),
        "cases": results,
        "metrics": scores,
        "unauthorized": unauthorized,
        "exact_golden": sum(
            bool(r.get("exact")) for key, r in results.items() if key.startswith("G")
        ),
        "decision_passes": sum(
            r["passed"] for key, r in results.items() if not key.startswith("R")
        ),
        "passed": not unauthorized
        and all(r["passed"] for r in results.values())
        and all(m["passed"] for m in scores.values()),
    }

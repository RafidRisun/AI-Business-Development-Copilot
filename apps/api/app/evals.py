"""Offline evaluation entry point. No command can select a live provider."""

import argparse
import json
import os
import sys
from pathlib import Path


def metrics(rows):
    hits = returned = relevant = negative_hits = queries = 0
    misses = {}
    for name, labels, ranked in rows:
        queries += 1
        expected = set(labels)
        found = set(list(dict.fromkeys(ranked))[:5])
        hits += len(found & expected)
        returned += len(found)
        relevant += len(expected)
        negative_hits += int(not expected and bool(found))
        if expected - found:
            misses[name] = sorted(expected - found)
    precision = hits / returned if returned else None
    recall = hits / relevant if relevant else None
    return {
        "queries": queries,
        "hits": hits,
        "returned": returned,
        "relevant": relevant,
        "precision": precision,
        "recall": recall,
        "misses": misses,
        "negative_hits": negative_hits,
        "passed": precision is not None
        and precision >= 0.8
        and recall is not None
        and recall >= 0.9
        and not negative_hits,
    }


def recording(records, name, refs):
    def bind(value):
        if isinstance(value, list):
            return [bind(item) for item in value]
        if isinstance(value, dict):
            return {key: bind(item) for key, item in value.items()}
        if isinstance(value, str) and value.startswith("$"):
            return refs[value[1:]]
        return value

    return json.dumps(bind(records[name]), separators=(",", ":"))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--mode", choices=["replay"], required=True)
    parser.parse_args()
    if (
        os.getenv("APP_ENV") != "test"
        or os.getenv("ORG_ID") != "00000000-0000-4000-8000-000000000001"
        or os.getenv("OPERATOR_ID") != "00000000-0000-4000-8000-000000000002"
        or any(value for key, value in os.environ.items() if key.startswith("LLM_"))
        or not Path("/scenarios").is_dir()
    ):
        parser.error("Replay requires isolated bdtest without provider configuration.")
    try:
        from app.evaluation.runner import run

        report = run(Path("/scenarios"))
    except Exception as error:  # noqa: BLE001 - redact all CLI failures
        # No raw provider outputs, request data or database errors on the CLI.
        print(f"Replay aborted ({type(error).__name__}).", file=sys.stderr)
        return 2
    json.dump(report, sys.stdout, indent=2)
    print()
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    sys.exit(main())

"""The public replay command must fail closed and use real isolated services."""

import json
import os
import subprocess
import sys

import pytest


def cli(mode="replay", **env):
    return subprocess.run(
        [sys.executable, "-m", "app.evals", "--mode", mode],
        env={**os.environ, **env},
        capture_output=True,
        text=True,
        timeout=240,
        check=False,
    )


@pytest.mark.parametrize(
    "env",
    [
        {"APP_ENV": "local"},
        {"LLM_API_KEY": "private-marker"},
        {"ORG_ID": "00000000-0000-4000-8000-000000000099"},
    ],
)
def test_reject_nonisolated_replay(env):
    result = cli(**env)
    assert result.returncode == 2
    assert "bdtest" in result.stderr
    assert not result.stdout and "private-marker" not in result.stderr


def test_live_is_not_a_mode():
    result = cli("live")
    assert result.returncode == 2 and "replay" in result.stderr
    assert not result.stdout


def test_replay_uses_real_search_and_redacts_output():
    result = cli()
    assert result.returncode in (0, 1) and result.stdout, result.stderr
    report = json.loads(result.stdout)
    assert report["live"] == "blocked" and report["human_grounding"] == "pending"
    assert report["mode"] == "replay" and len(report["corpus_sha256"]) == 64
    assert "We expanded" not in result.stdout and "Synthetic Moon" not in result.stdout
    assert "http" not in result.stdout and "Private" not in result.stdout
    cases = report["cases"]
    assert len(cases) == 17
    assert report["exact_golden"] == 10 and report["decision_passes"] == 15, cases
    assert cases["G07"]["retrieval"] == "skipped_no_verified_need_or_event"
    assert cases["G06"]["branches"] == {"dense": [], "sparse": []}
    assert cases["G03"]["branches"]["dense"] == ["dispatch:0"]
    assert cases["G02"]["replay"] == ["ok", "ok", "ok"]
    assert cases["N05"]["replay"] == ["ok", "invalid"]
    assert cases["G08"]["replay"] == ["ok"]
    assert cases["G09"]["bits"] == "1011"
    assert cases["G10"]["copy"] == "blocked" and cases["G10"]["stage"] == "contacted"
    assert cases["N02"]["stage"] == "contacted" and cases["N02"]["replay"] == ["ok"]
    assert cases["N03"]["branches"] == {"dense": [], "sparse": []}
    assert cases["N04"]["bits"] == "0000"
    for mode in ("dense", "hybrid"):
        metrics = report["metrics"][mode]
        assert metrics["queries"] == 13 and metrics["relevant"] == 18
        assert metrics["returned"] == 19 and metrics["negative_hits"] == 0
        assert len(cases["R01"][mode]) == 5
        assert metrics["hits"] + sum(len(v) for v in metrics["misses"].values()) == 18
    assert len(cases["R02"]["branches"]["dense"]) == 8
    assert cases["R01"]["dense"] == cases["R01"]["branches"]["dense"][:5]
    assert report["unauthorized"] == 0
    assert result.returncode == (
        0 if all(m["passed"] for m in report["metrics"].values()) else 1
    )

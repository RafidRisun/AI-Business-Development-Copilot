import shutil
from datetime import UTC, datetime
from pathlib import Path
from types import SimpleNamespace

import pytest

from app.ai.retrieval import filters
from app.core.settings import settings
from app.evals import metrics, recording
from app.evaluation.audit import in_scope
from app.evaluation.decisions import check_ledger
from app.evaluation.fixtures import ReplayError
from app.evaluation.runner import dataset


def test_micro_counts_include_empty_positives_and_negative_returns():
    result = metrics(
        [
            ("a", ["1", "2", "3", "4", "5", "6"], ["1", "1", "2", "3", "4", "x", "6"]),
            ("b", ["9"], []),
            ("c", [], ["z"]),
        ]
    )
    assert result["precision"] == 4 / 6 and result["recall"] == 4 / 7
    assert result["negative_hits"] == 1 and not result["passed"]
    assert result["misses"] == {"a": ["5", "6"], "b": ["9"]}


def test_undefined_and_safety_gates_fail_even_with_high_average():
    assert not metrics([("empty", [], [])])["passed"]
    assert metrics([("miss", ["x"], [])])["precision"] is None
    assert not metrics([("negative", [], ["x"])])["passed"]
    exact = [("a", list("12345"), list("12345"))]
    assert metrics(exact)["passed"]
    assert not metrics([*exact, ("c", [], ["z"])])["passed"]
    assert not metrics([("a", list("12345"), list("1234"))])["passed"]
    assert not metrics([("a", list("123"), list("12345"))])["passed"]


def test_missing_recording_and_unbound_placeholder_fail_closed():
    with pytest.raises(KeyError):
        recording({}, "missing", {})
    with pytest.raises(KeyError):
        recording({"x": {"proof": "$P"}}, "x", {})


def test_scope_audit_fails_on_missing_or_changed_org_revision_or_expiry():
    now = datetime.now(UTC)
    target = SimpleNamespace(
        regions=["GB"], required_domains=["retail"], required_technologies=[]
    )
    scope = filters(target, ["checkout"], ["edition"], now)

    def check(value):
        return in_scope(value, {"edition"}, "checkout", "retail", str(settings.org_id))

    assert check(scope)
    for index in range(len(scope["must"])):
        assert not check({"must": scope["must"][:index] + scope["must"][index + 1 :]})
    assert not in_scope(scope, {"other"}, "checkout", "retail", str(settings.org_id))
    assert not in_scope(scope, {"edition"}, "checkout", "retail", "other")


@pytest.mark.parametrize("location", ["manifest", "tasks"])
def test_zero_matches_cannot_hide_foreign_evidence(location):
    gold, labels, _, _, _ = dataset(Path("/scenarios"))
    case = gold["cases"][4]
    report = {
        "total": 0,
        "gaps": list("MTPR"),
        "next_action": "park",
        "conflict": False,
        "rubric": "v1",
        "matches": [],
        "manifest": [],
        "tasks": [],
        "factors": [
            {
                "key": k,
                "weight": 1,
                "points": 0,
                "reason": labels["research"][k],
                "gap": "missing",
                "refs": [],
            }
            for k in "MTPR"
        ],
    }
    report[location] = [
        {"ref": {"kind": "proof", "id": "foreign"}, "included": ["foreign"]}
    ]
    with pytest.raises(ReplayError, match="scope"):
        check_ledger(case, labels, {}, report, {"hybrid": []})


def test_missing_recordings_stop_before_seeding(tmp_path):
    for name in ("day3.json", "day6.json"):
        shutil.copyfile(Path("/scenarios") / name, tmp_path / name)
    (tmp_path / "recordings.json").write_text("{}")
    with pytest.raises(ReplayError, match="recordings"):
        dataset(tmp_path)

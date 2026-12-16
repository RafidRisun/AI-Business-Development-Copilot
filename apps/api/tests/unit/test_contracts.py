import json
from uuid import uuid4

import pytest
from pydantic import ValidationError


def test_strict_refusal():
    from app.ai.contracts import SolutionMatchV1

    refusal = {
        "task": "solution_match",
        "schema_version": "v1",
        "status": "blocked",
        "gaps": [{"field": "P", "reason": "missing"}],
    }
    assert (
        SolutionMatchV1.model_validate_json(json.dumps(refusal)).root.status
        == "blocked"
    )
    for edit in [
        {"result": None},
        {"gaps": []},
        {"score": 4},
        {"schema_version": 1},
        {"task": "qualification"},
    ]:
        with pytest.raises(ValidationError):
            SolutionMatchV1.model_validate_json(json.dumps(refusal | edit))


def test_no_model_arithmetic_or_citation_swaps():
    from app.ai.contracts import Ref
    from app.ai.qualification import validate
    from app.reviews.fit import ledger

    refs = {"T": [Ref(kind="signal", id=uuid4())]}
    factors, _, _ = ledger(refs, {})
    rows = [
        {"key": f.key, "refs": f.model_dump(mode="json")["refs"]}
        for f in reversed(factors)
    ]
    body = {
        "task": "qualification",
        "schema_version": "v1",
        "status": "ok",
        "result": {"factors": rows, "question": "P"},
        "gaps": [{"field": k, "reason": "missing"} for k in "MPR"],
    }
    validate(json.dumps(body), factors)
    for edit in [
        {"score": 4},
        {"question": "T"},
        {"factors": rows[:3] + [rows[1]]},
        {
            "factors": rows[:2]
            + [{"key": "T", "refs": [{"kind": "signal", "id": str(uuid4())}]}]
            + rows[3:]
        },
    ]:
        with pytest.raises(ValueError):
            validate(json.dumps(body | {"result": body["result"] | edit}), factors)

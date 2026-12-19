from app.ai.context import execute, pair_data, target_state
from app.ai.contracts import Ref, SolutionMatchV1, check_gaps


def validate(raw, items):
    output = SolutionMatchV1.model_validate_json(raw).root
    allowed = {item["id"]: item for item in items}
    has_case = any(item["kind"] == "case_study" for item in items)
    check_gaps(output, {} if has_case else {"case": "missing"})
    if output.status != "ok":
        return output
    seen = set()
    for choice in output.result.matches:
        p = allowed.get(choice.proof.id)
        if not p or choice.proof.kind != "proof" or choice.proof.id in seen:
            raise ValueError("Not an eligible distinct proof")
        seen.add(choice.proof.id)
        if (
            choice.signal != Ref(kind="signal", id=p["signal"]["id"])
            or choice.use_case != p["use_case"]
            or choice.relation != p["relation"]
            or choice.rationale
            != ("need_match" if p["relation"] == "stated_need" else "event_hypothesis")
        ):
            raise ValueError("Unsupported pairing")
        if choice.case:
            case = allowed.get(choice.case.id)
            if (
                choice.case.kind != "proof"
                or not case
                or case["kind"] != "case_study"
                or case["signal"]["id"] != choice.signal.id
                or case["use_case"] != choice.use_case
                or case["seller"] != p["seller"]
                or choice.case == choice.proof
            ):
                raise ValueError("Unsupported case")
    return output


def match(search, target, signals, exclusions, provider):
    items = [pair_data(p, signals[p.signal_id]) for p in search.matches]
    return execute(
        "solution_match",
        target_state(target, search.reviewed_at, exclusions),
        items,
        1,
        provider,
        validate,
    )

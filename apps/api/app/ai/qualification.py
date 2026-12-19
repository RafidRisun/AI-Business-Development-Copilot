from app.ai.context import execute, pair_data, passage, target_state
from app.ai.contracts import QualificationV1, check_gaps


def validate(raw, factors):
    output = QualificationV1.model_validate_json(raw).root
    missing = {f.key: f.gap for f in factors if not f.points}
    check_gaps(output, missing)
    if output.status == "ok":
        result = output.result
        if {f.key: f.refs for f in result.factors} != {f.key: f.refs for f in factors}:
            raise ValueError("Citations differ from ledger")
        allowed_questions = set(missing) or {None}
        if result.question not in allowed_questions:
            raise ValueError("Question must address an actual gap")
    return output


def qualify(search, target, signals, exclusions, factors, provider):
    items = []
    for f in factors:
        if not f.refs:
            continue
        signal = signals[f.refs[0].id]
        if f.key == "P":
            pair = pair_data(search.matches[0], signal)
            if any(i["id"] == signal.id for i in items):
                pair["signal"] = {"id": signal.id}
            items.append(dict(factor="P", **pair))
        else:
            items.append(dict(factor=f.key, ids=[signal.id], **passage(signal)))
    state = target_state(target, search.reviewed_at, exclusions)
    state["ledger"] = {f.key: [f.weight, f.points, f.gap] for f in factors}
    return execute(
        "qualification",
        state,
        items,
        len(items),
        provider,
        lambda raw, _: validate(raw, factors),
    )

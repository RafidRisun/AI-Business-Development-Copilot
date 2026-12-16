from itertools import product
from uuid import uuid4

import pytest


@pytest.mark.parametrize("bits", list(product([0, 1], repeat=4)))
def test_rubric(bits):
    from app.ai.contracts import Ref
    from app.reviews.fit import ledger

    refs = {k: [Ref(kind="signal", id=uuid4())] for k, v in zip("MTPR", bits) if v}
    if "P" in refs:
        refs["P"].append(Ref(kind="proof", id=uuid4()))
    factors, total, action = ledger(refs, {})
    assert [f.key for f in factors] == list("MTPR")
    assert [f.points for f in factors] == list(bits)
    assert total == sum(bits)
    assert action == ["park", "park", "research", "research", "review"][total]
    assert all(
        f.reason and f.weight == 1 and f.refs == refs.get(f.key, []) for f in factors
    )

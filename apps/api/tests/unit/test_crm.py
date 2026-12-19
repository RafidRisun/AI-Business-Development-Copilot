from datetime import UTC, date, datetime
from itertools import pairwise, product

import pytest

from app.ai.context import assemble
from app.crm.rules import EDGES, business_day, safe_cell

STAGES = ["research", "qualified", "contacted", "discovery", "parked"]


@pytest.mark.parametrize("before,after", list(product(STAGES, repeat=2)))
def test_edges(before, after):
    legal = (
        (before, after) in set(pairwise(STAGES))
        or (before != "parked" and after == "parked")
        or (before, after) == ("parked", "research")
    )
    assert (after in EDGES[before]) == legal


@pytest.mark.parametrize(
    "prefix", ["=", "+", "-", "@", "  =", "\t+", "\ufeff@", "\r-", "＝"]
)
def test_spreadsheet(prefix):
    assert safe_cell(prefix + "formula").startswith("'")
    assert safe_cell('ঢাকা, "A"') == 'ঢাকা, "A"'


def test_dhaka():
    assert business_day(datetime(2026, 12, 16, 18, tzinfo=UTC)) == date(2026, 12, 17)


def test_follow_budget():
    items = [{"id": 1, "note": "a" * 2000}, {"id": 2, "note": "ব" * 200}]
    ctx = assemble("follow_up", {}, items)
    assert ctx.pruned == 1 and ctx.total <= 4800 and ctx.units["reserve"] == 800
    with pytest.raises(ValueError, match="context_overflow"):
        assemble("follow_up", {}, items, 2)
    with pytest.raises(ValueError, match="context_overflow"):
        assemble("follow_up", {"oversize": "a" * 800}, items)

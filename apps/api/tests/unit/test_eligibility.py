from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest

from app.index import digest
from app.prospects.schemas import Profile
from app.prospects.signals import Signal

NOW = datetime(2026, 12, 16, 12, tzinfo=UTC)
TARGET = Profile(
    regions=["GB"], industries=["retail"], buyer_role="QA", use_cases=["checkout"]
)


def fact(**kw):
    return Signal(
        **(
            {
                "id": uuid4(),
                "source_id": uuid4(),
                "prospect_id": uuid4(),
                "kind": "event",
                "version": 1,
                "state": "verified",
                "reviewed_at": NOW,
                "captured_at": NOW,
                "excerpt": "Launch",
                "publisher": "Test",
                "url": "https://test.example/qa",
                "checksum": digest("Launch"),
                "use_cases": ["checkout"],
            }
            | kw
        )
    )


@pytest.mark.parametrize(
    "age,reason",
    [(-1, "future"), (0, None), (90, None), (91, "stale"), (None, "undated")],
)
def test_publication_age(age, reason):
    from app.prospects.signals import assess

    event = fact(
        published_on=(NOW.date() - timedelta(days=age)).isoformat()
        if age is not None
        else None
    )
    assert assess(event, TARGET, NOW, set())[0] == reason


@pytest.mark.parametrize(
    "opts,reason",
    [
        ({"kind": "route", "function": "Team", "buyer_role": "IT"}, "incompatible"),
        (
            {
                "kind": "route",
                "function": "Team",
                "buyer_role": "QA",
                "url": "https://test.example/",
            },
            "incompatible",
        ),
        ({"kind": "profile", "region": "US", "industry": "retail"}, "incompatible"),
        ({"kind": "need", "reviewed_at": NOW - timedelta(days=91)}, "stale"),
        ({"state": "pending"}, "unverified"),
        ({"state": "revoked"}, "revoked"),
        ({"kind": "need", "conflict_group": "x"}, "disputed"),
    ],
)
def test_exclusions(opts, reason):
    from app.prospects.signals import assess

    assert assess(fact(**opts), TARGET, NOW, {"x"})[0] == reason


def test_exact_seller_expiry_is_exclusive():
    from app.ai.retrieval import compatible

    row = {
        "approved": NOW - timedelta(days=1),
        "expires_at": NOW,
        "use_cases": ["checkout"],
        "region": ["gb"],
        "domain": [],
        "tech_stack": [],
    }
    assert compatible(row, TARGET, ["checkout"], NOW - timedelta(microseconds=1))
    assert not compatible(row, TARGET, ["checkout"], NOW)

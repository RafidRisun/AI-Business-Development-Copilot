import asyncio
from datetime import UTC, datetime, timedelta

import httpx
import pytest

from app.discover import feeds
from app.discover.feeds import Feed, Query, parse
from app.discover.match import match, public_query
from app.prospects.schemas import Profile

NOW = datetime.now(UTC)
ACTIVE = int((NOW - timedelta(days=1)).timestamp())
HOST = "https://himalayas.app/companies/store/jobs/test"


def job(**kwargs):
    return {
        "title": "QA Engineer",
        "companyName": "Retail labs",
        "applicationLink": HOST,
        "pubDate": ACTIVE,
        "expiryDate": ACTIVE + 604800,
        "employmentType": "Full Time",
        "locationRestrictions": ["United Kingdom"],
        "categories": ["Shopify"],
    } | kwargs


def project(**kwargs):
    return {
        "title": "Checkout testing",
        "status": "active",
        "frontend_project_status": "open",
        "time_submitted": ACTIVE,
        "seo_url": "testing/checkout",
        "type": "fixed",
        "deleted": False,
        "nonpublic": False,
        "currency": {"code": "USD"},
        "budget": {"minimum": 50, "maximum": 100},
        "jobs": [{"name": "QA"}],
    } | kwargs


def company(**kwargs):
    return {
        "name": "Shop",
        "one_liner": "Online retail",
        "status": "Active",
        "website": "https://www.shop.example/store",
        "regions": ["United Kingdom"],
        "url": "https://www.ycombinator.com/companies/shop",
    } | kwargs


def test_untrusted_feeds_skip_unsafe_links_bad_rows_and_private_projects():
    jobs = parse(
        "Himalayas",
        {
            "jobs": [
                job(
                    applicationLink="https://himalayas.app@bad.example/companies/store/jobs/test"
                ),
                job(applicationLink="javascript:alert(1)"),
                job(pubDate="bad"),
                None,
                job(),
            ]
        },
    )
    assert [j.url for j in jobs] == [HOST]
    projects = parse(
        "Freelancer",
        {
            "result": {
                "projects": [
                    project(deleted=True),
                    project(nonpublic=True),
                    project(status="closed"),
                    project(frontend_project_status="awarded"),
                    project(seo_url="../redirect"),
                    project(),
                ]
            }
        },
    )
    assert [p.url for p in projects] == [
        "https://www.freelancer.com/projects/testing/checkout"
    ]
    assert "USD" in projects[0].pay
    clients = parse(
        "YC-OSS",
        [
            company(status="Inactive"),
            company(website="https://127.0.0.1"),
            company(website="https://user@shop.example"),
            company(website="https://host.local"),
            company(website="https://bad.example\\@other.example"),
            company(),
        ],
    )
    assert [c.host for c in clients] == ["shop.example"]


def test_closed_future_and_duplicate_results_removed_at_read_time():
    target = Profile(service="QA", regions=["GB"])
    rows = parse(
        "Himalayas",
        {
            "jobs": [
                job(),
                job(),
                job(expiryDate=ACTIVE + 10, title="Old QA"),
                job(pubDate=ACTIVE + 172800, title="Future QA"),
                job(
                    locationRestrictions=["France"],
                    title="French QA",
                    applicationLink=HOST + "2",
                ),
                job(
                    title="Copywriter",
                    categories=[],
                    companyName="Other",
                    applicationLink=HOST + "3",
                ),
            ]
        },
    )
    results = match([Feed("Himalayas", rows)], target, [], {}, NOW, False)
    assert [r.title for r in results] == ["QA Engineer"]
    assert len(match([Feed("Himalayas", rows)], target, [], {}, NOW, True)) == 2


def test_no_host_guess_and_no_suppressed_companies():
    target = Profile(industries=["retail"], regions=["GB"])
    rows = parse("YC-OSS", [company(), company(website="https://careers.shop.example")])
    assert not match(
        [Feed("YC-OSS", rows)], target, [], {"shop.example": None}, NOW, False
    )


def test_tenders_require_active_status_buyer_website_and_open_deadline():
    tender = {
        "status": "active",
        "title": "Software testing",
        "tenderPeriod": {"endDate": (NOW + timedelta(days=2)).isoformat()},
    }
    notice = {
        "id": "123456-2026",
        "date": (NOW - timedelta(days=1)).isoformat(),
        "tender": tender,
        "buyer": {"id": "1", "name": "Council"},
        "parties": [
            {"id": "2", "details": {"url": "https://wrong.example"}},
            {
                "id": "1",
                "details": {"url": "https://council.example"},
                "roles": ["buyer"],
            },
        ],
    }
    rows = parse(
        "Find a Tender",
        {
            "releases": [
                notice,
                notice | {"tender": tender | {"status": "cancelled"}},
                notice | {"parties": []},
            ]
        },
    )
    assert [x.host for x in rows] == ["council.example"]
    assert rows[0].url.endswith("/Notice/123456-2026")
    assert not match(
        [Feed("Find a Tender", rows)],
        Profile(service="Testing"),
        [],
        {},
        NOW + timedelta(days=3),
        False,
    )


def test_remote_filter_uses_only_fixed_categories():
    target = Profile(
        regions=["United Kingdom"],
        service="Sensitive Acme checkout testing",
        buyer_role="Private role",
    )
    query = public_query(target, [], False)
    assert query == Query("QA", "GB")
    assert "Sensitive" not in str(query)


@pytest.mark.parametrize(
    "failure", [httpx.ReadTimeout("private"), ValueError("private")]
)
def test_partial_outage_and_short_lived_cache_do_not_create_fixtures(
    monkeypatch, failure
):
    calls = []

    async def fetch(client, url, params):
        calls.append(url)
        if "himalayas.app" in url:
            return {"jobs": [job()]}
        raise failure

    monkeypatch.setattr(feeds, "_fetch", fetch)
    monkeypatch.setattr(feeds, "_cache", {})
    from app.core.settings import settings

    monkeypatch.setattr(settings, "app_env", "local")
    first = asyncio.run(feeds.load(Query("QA", "GB")))
    again = asyncio.run(feeds.load(Query("QA", "GB")))
    assert len(calls) == len(first) == 4
    assert sum(len(f.rows) for f in again) == 1
    assert sum(f.unavailable for f in first) == 3
    assert "private" not in str(first)


def test_industry_and_service_outweigh_incidental_portfolio_or_buyer_words():
    from uuid import uuid4

    profile = Profile(
        service="E-commerce testing",
        buyer_role="Head of QA",
        industries=["Retail"],
        regions=["GB"],
    )
    proof = {
        "id": uuid4(),
        "wording": "We test online payments after a purchase.",
        "use_cases": ["checkout_regression"],
        "tech_stack": [],
    }
    clients = [
        company(
            name="Health lab",
            one_liner="Tests for disease",
            website="https://lab.example",
        ),
        company(
            name="Finance",
            one_liner="Payments for businesses",
            website="https://pay.example",
        ),
        company(),
    ]
    jobs = [
        job(title="Food assessor", categories=["QA"], applicationLink=HOST + "1"),
        job(
            title="Quality Assurance Specialist",
            categories=["Underwriting"],
            applicationLink=HOST + "2",
        ),
        job(title="Payments QA", categories=["Software testing"]),
    ]
    feeds = [
        Feed("YC-OSS", parse("YC-OSS", clients)),
        Feed("Himalayas", parse("Himalayas", {"jobs": jobs})),
    ]
    items = match(feeds, profile, [proof], {}, NOW, False)
    assert [r.title for r in items] == ["Payments QA", "Shop"]


def test_remote_eligibility_is_explicit_and_freelance_titles_go_to_projects():
    row = job(
        title="Freelance QA tester",
        employmentType="Part Time",
        locationRestrictions=["Germany", "France", "United Kingdom"],
    )
    matches = match(
        [Feed("Himalayas", parse("Himalayas", {"jobs": [row]}))],
        Profile(service="Testing", regions=["GB"]),
        [],
        {},
        NOW,
        False,
    )
    assert matches[0].kind == "project"
    assert "United Kingdom" in matches[0].location


def test_testing_related_job_titles_do_not_match_unrelated_category_pairs():
    rows = parse(
        "Himalayas",
        {
            "jobs": [
                job(
                    title="Electrical certification manager",
                    categories=["QA", "Engineer"],
                ),
                job(title="QA Engineer", categories=[], applicationLink=HOST + "2"),
            ]
        },
    )
    results = match(
        [Feed("Himalayas", rows)],
        Profile(service="Testing", buyer_role="Head of QA"),
        [],
        {},
        NOW,
        False,
    )
    assert [r.title for r in results] == ["QA Engineer"]


def test_hourly_prices_show_whole_numbers_and_keep_fractional_amounts():
    item = project(type="hourly", budget={"minimum": 2.0, "maximum": 8.75})
    rows = parse("Freelancer", {"result": {"projects": [item]}})
    assert rows[0].pay == "USD 2–8.75 / hour"


def test_full_time_is_not_a_skill_and_tech_filters_must_be_met():
    from uuid import uuid4

    proof = {
        "id": uuid4(),
        "wording": "Full stack development",
        "use_cases": ["web"],
        "tech_stack": [],
    }
    rows = parse(
        "Himalayas",
        {
            "jobs": [
                job(title="Tax specialist", categories=["Accounting"]),
                job(
                    title="Web designer",
                    categories=["React"],
                    applicationLink=HOST + "2",
                ),
            ]
        },
    )
    results = match([Feed("Himalayas", rows)], Profile(), [proof], {}, NOW, False)
    assert [r.title for r in results] == ["Web designer"]
    assert not match(
        [Feed("Himalayas", rows)],
        Profile(required_technologies=["Python"]),
        [proof],
        {},
        NOW,
        False,
    )

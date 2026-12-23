"""Discover is a search, never evidence or an implicit CRM import."""

from uuid import uuid4

from test_retrieval import decision, new_org, post, upload

from app.core.settings import settings


def test_discovery_requires_an_operator(api):
    denied = api.get("/v1/discover", headers={"Authorization": "bad"})
    assert denied.status_code == 401


def test_new_workspace_does_not_fetch_or_inherit_results(api, monkeypatch):
    monkeypatch.setattr(settings, "org_id", new_org())
    result = api.get("/v1/discover")
    assert result.status_code == 200
    assert result.json()["sources"] == []
    assert result.json()["items"] == []


def test_private_or_revoked_portfolio_cannot_supply_matches(api, monkeypatch):
    from app.discover import routes
    from app.discover.feeds import Feed, Listing

    monkeypatch.setattr(settings, "org_id", new_org())
    post(api, "/target", {"regions": ["GB"], "service": "Translation"}, 0)
    revision = upload(
        api, str(uuid4()) + ".md", "We build robots.\n\nSecret machinery."
    )
    api.tag = "robotics"
    ready = decision(api, revision)
    company = "https://www.ycombinator.com/companies/"
    seen = []

    async def load(query):
        seen.append(query)
        return [
            Feed(
                "YC-OSS",
                [
                    Listing(
                        kind="client",
                        source="YC-OSS",
                        title=title,
                        url=company + slug,
                        host=slug + ".example",
                        regions=("United Kingdom",),
                    )
                    for slug, title in [
                        ("ok", "Lab robots"),
                        ("bad", "Secret machinery"),
                    ]
                ],
            )
        ]

    monkeypatch.setattr(routes, "load", load)
    before = api.get("/v1/prospects").json()
    data = api.get("/v1/discover").json()
    assert [item["host"] for item in data["items"]] == ["ok.example"]
    assert data["items"][0]["chunk_id"] == ready["chunks"][0]["id"]
    assert "machinery" not in str(data)
    assert "robots" not in str(seen)
    assert api.get("/v1/prospects").json() == before
    with monkeypatch.context() as scope:
        scope.setattr(settings, "org_id", new_org())
        post(api, "/target", {"regions": ["GB"], "service": "Translation"}, 0)
        assert api.get("/v1/discover").json()["items"] == []
    post(
        api,
        f"/portfolio/{ready['id']}/decision",
        {"action": "revoke", "reason": "Retired"},
        ready["version"],
        200,
    )
    assert api.get("/v1/discover").json()["items"] == []


def test_profile_change_during_external_read_requires_a_new_search(api, monkeypatch):
    from app.core.session import connect
    from app.discover import routes

    org = new_org()
    monkeypatch.setattr(settings, "org_id", org)
    post(api, "/target", {"service": "Software testing"}, 0)

    async def change_target(query):
        with connect() as db:
            db.execute("SELECT set_config('app.org',%s,true)", (str(org),))
            db.execute(
                "INSERT INTO targets(org_id,actor_id,version,service) VALUES(%s,%s,2,'Marketing')",
                (org, settings.operator_id),
            )
        return []

    monkeypatch.setattr(routes, "load", change_target)
    assert api.get("/v1/discover").status_code == 412

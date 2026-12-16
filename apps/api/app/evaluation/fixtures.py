"""Synthetic input adapter for the isolated CLI process only."""

from datetime import UTC, date, datetime, timedelta
from time import sleep
from unittest.mock import patch
from uuid import uuid4

from app.core.session import connect
from app.core.settings import settings


def require(condition, code):
    if not condition:
        raise ReplayError(code)


class ReplayError(Exception):
    """Only constant diagnostic codes are safe to print."""


def organization():
    require(settings.app_env == "test", "test_only")
    org = uuid4()
    with connect() as db:
        db.execute("SELECT set_config('app.org',%s,true)", (str(org),))
        db.execute(
            "INSERT INTO organizations(org_id,name) VALUES(%s,'Synthetic replay')",
            (org,),
        )
        db.execute(
            "INSERT INTO operators(org_id,id) VALUES(%s,%s)",
            (org, settings.operator_id),
        )
        db.execute(
            "INSERT INTO targets(org_id,actor_id,version) VALUES(%s,%s,0)",
            (org, settings.operator_id),
        )
    return org


class API:
    def __init__(self, client):
        self.client = client

    def get(self, path):
        result = self.client.get("/v1" + path)
        require(result.status_code == 200, "read")
        return result.json()

    def post(self, path, body, version=None, status=201):
        headers = {"Idempotency-Key": str(uuid4())}
        if version is not None:
            headers["If-Match"] = str(version)
        result = self.client.request(
            "PUT" if path == "/target" else "POST",
            "/v1" + path,
            json=body,
            headers=headers,
        )
        require(
            result.status_code == status,
            f"write_{path.split('/')[-1]}_{result.status_code}",
        )
        return result.json()

    def signal(self, path, kind, text, **fields):
        account = self.get(path)
        data = dict(
            kind=kind,
            excerpt=text,
            publisher="Synthetic buyer",
            url="https://" + account["host"] + "/" + kind,
            **fields,
        )
        signal = self.post(path + "/signals", data, account["version"])
        self.post(
            "/signals/" + signal["id"] + "/decision",
            {"action": "verify", "reason": "Synthetic review"},
            1,
            200,
        )
        return {"kind": "signal", "id": signal["id"]}

    def source(self, name, source, tag, expired=False):
        domain, kind, text = source
        edition = self.post(
            "/portfolio",
            {
                "reference": name + ".md",
                "title": "Synthetic QA",
                "publisher": "Synthetic seller",
                "kind": kind,
                "text": "# Checkout\n\n" + text,
            },
        )
        body = {
            "action": "approve",
            "spans": [0],
            "use_cases": [tag],
            "region": ["GB"],
            "domain": [domain],
        }
        if expired:
            expiry = datetime.now(UTC) + timedelta(seconds=3)
            body["expires_at"] = expiry.isoformat()
        ready = self.post("/portfolio/" + edition["id"] + "/decision", body, 1, 200)
        require(ready["index_state"] == "ready", "index")
        if expired:
            sleep(max(0, (expiry - datetime.now(UTC)).total_seconds()))
        return ready["chunks"][0]["id"], edition["id"]

    def seed(self, case, gold, day):
        sector = case["industry"] or "retail"
        tag = case["tag"]
        self.post(
            "/target",
            {
                "regions": ["GB"],
                "industries": [sector],
                "required_domains": [sector],
                "buyer_role": "QA",
                "service": "Integration testing",
                "use_cases": [tag],
            },
            0,
        )
        path = (
            "/prospects/"
            + self.post("/prospects", {"website": case["id"] + ".example"})["id"]
        )
        refs = {}
        if case["industry"]:
            refs["M"] = self.signal(
                path,
                "profile",
                case.get("profile", gold["profiles"][sector]),
                industry=sector,
                region=case.get("region", "GB"),
            )
        if case.get("namesake"):
            twin = (
                "/prospects/"
                + self.post("/prospects", {"website": case["namesake"]})["id"]
            )
            self.signal(
                twin, "profile", gold["profiles"][sector], industry=sector, region="GB"
            )
            self.signal(
                twin,
                "event",
                gold["cases"][1]["event"],
                published_on=day.isoformat(),
                use_cases=[tag],
            )
            self.signal(
                twin,
                "route",
                gold["route"],
                buyer_role="QA",
                function="Supplier intake",
            )
        if case["event"]:
            published = None
            if case["date"]:
                age = date.fromisoformat(gold["as_of"]) - date.fromisoformat(
                    case["date"]
                )
                published = (day - age).isoformat()
            fields = {
                "use_cases": [tag],
                "published_on": published,
                "conflict_group": "launch" if case.get("counter") else None,
            }
            refs["T"] = self.signal(path, "event", case["event"], **fields)
            if case.get("counter"):
                counter = self.signal(path, "event", case["counter"], **fields)
                self.post(
                    "/signals/" + counter["id"] + "/decision",
                    {"action": "dispute", "reason": "Contradictory launch"},
                    2,
                    200,
                )
        if case.get("need"):
            refs["need"] = self.signal(path, "need", case["need"], use_cases=[tag])
        if case["route"]:
            refs["R"] = self.signal(
                path,
                "route",
                case.get("route_text", gold["route"]),
                buyer_role=case.get("role", "QA"),
                function="Supplier intake",
            )

        chunks = {}
        revisions = set()
        for name in case["sources"]:
            source = gold["sources"][name]
            if case.get("foreign"):
                with patch.object(settings, "org_id", organization()):
                    self.source(name, source, tag)
                continue
            chunk, revision = self.source(name, source, tag, case.get("expired", False))
            if not case.get("expired"):
                revisions.add(revision)
                if source[0] == sector:
                    chunks[chunk] = name + ":0"
        if case.get("foreign") or case.get("expired"):
            _, revision = self.source(
                "local",
                ["retail", "service", "Synthetic training service."],
                "training",
            )
            revisions.add(revision)
        require(set(case["eligible"]) <= set(chunks.values()), "label_binding")
        if case["eligible"] and "bits" in case:
            with connect() as db:
                db.execute(
                    "SELECT set_config('app.org',%s,true)", (str(settings.org_id),)
                )
                chunk = next(k for k, v in chunks.items() if v == case["eligible"][0])
                row = db.execute(
                    "SELECT id FROM proofs WHERE chunk_id=%s", (chunk,)
                ).fetchone()
                refs["P"] = {"kind": "proof", "id": str(row["id"])}
        return path, refs, chunks, revisions

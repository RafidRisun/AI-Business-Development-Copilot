"""Observe Qdrant responses before the production LangChain retriever fuses ranks."""

from app import index
from app.core.settings import settings
from app.evaluation.fixtures import require


def in_scope(scope, revisions, tag, sector, org):
    must = scope["must"]
    when = next(
        (c["range"]["lte"] for c in must if c.get("key") == "metadata.recency"), None
    )
    if not when:
        return False
    expected = {
        "tenant_or_org_id": org,
        "revision_id": sorted(revisions),
        "permission": "external",
        "status": "approved",
        "embedding_version": index.SPACE,
        "evidence_type": ["service", "case_study"],
        "region": ["gb", "global"],
        "use_cases": [tag],
        "domain": [sector],
    }
    for key, value in expected.items():
        match = {"any": value} if isinstance(value, list) else {"value": value}
        if {"key": "metadata." + key, "match": match} not in must:
            return False
    return {
        "should": [
            {"is_empty": {"key": "metadata.expires_at"}},
            {"key": "metadata.expires_at", "range": {"gt": when}},
        ]
    } in must


class Trace:
    def __init__(self, case, chunks, revisions):
        self.call = index.call
        self.case = case
        self.chunks = chunks
        self.revisions = revisions
        self.branches = {}
        self.scope = None
        self.unauthorized = 0

    def __call__(self, method, path="", body=None, **options):
        if path != "/points/query":
            return self.call(method, path, body, **options)
        branch = body["using"]
        org = str(settings.org_id)
        scope = body["filter"]
        require(branch not in self.branches and body["limit"] == 12, "branch")
        require(self.scope is None or self.scope == scope, "unequal_filters")
        require(
            in_scope(
                scope, self.revisions, self.case["tag"], self.case["industry"], org
            ),
            "filter",
        )
        self.scope = scope
        result = self.call(method, path, body, **options)
        labels = []
        for point in result["points"]:
            meta = point["payload"]["metadata"]
            if (
                point["id"] not in self.chunks
                or meta["tenant_or_org_id"] != org
                or meta["revision_id"] not in self.revisions
                or meta["chunk_id"] != point["id"]
            ):
                self.unauthorized += 1
                raise ValueError("unauthorized")
            labels.append(self.chunks[point["id"]])
        self.branches[branch] = labels
        return result

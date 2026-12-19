"""Local embedding space and Qdrant transport. No runtime model downloads."""

import argparse
from functools import cache
from hashlib import sha256

import httpx
from fastembed import SparseTextEmbedding, TextEmbedding
from tokenizers import Tokenizer

from app.core.session import Problem
from app.core.settings import settings

COLLECTION = "seller_knowledge_v1"
SPACE = "bge-aa8f8b06-bm25-22b8d2af-v1"
FIELDS = {
    k: "keyword"
    for k in (
        "tenant_or_org_id",
        "item_id",
        "revision_id",
        "chunk_id",
        "domain",
        "tech_stack",
        "region",
        "use_cases",
        "evidence_type",
        "status",
        "permission",
        "content_hash",
        "embedding_version",
    )
}
FIELDS.update(recency="datetime", expires_at="datetime")


def digest(text):
    return sha256(text.encode()).hexdigest()


def unavailable():
    return Problem(
        503,
        "index_unavailable",
        "Evidence search unavailable. Check the index and retry.",
    )


@cache
def tokenizer():
    result = Tokenizer.from_file("/models/dense/tokenizer.json")
    result.no_truncation()
    result.no_padding()
    return result


@cache
def models():
    return (
        TextEmbedding(
            "BAAI/bge-small-en-v1.5", specific_model_path="/models/dense", threads=2
        ),
        SparseTextEmbedding("Qdrant/bm25", specific_model_path="/models/sparse"),
    )


def vectors(text, *, query=False):
    try:
        dense, sparse = models()
        d = next(dense.query_embed(text) if query else dense.embed([text]))
        s = next(sparse.query_embed(text) if query else sparse.embed([text]))
        return {
            "dense": d.tolist(),
            "sparse": {"indices": s.indices.tolist(), "values": s.values.tolist()},
        }
    except Exception as exc:
        raise unavailable() from exc


def call(method, path="", body=None, *, missing_ok=False):
    try:
        response = httpx.request(
            method,
            settings.qdrant_url + "/collections/" + COLLECTION + path,
            json=body,
            timeout=4,
            trust_env=False,
        )
        if missing_ok and response.status_code == 404:
            return None
        response.raise_for_status()
        return response.json()["result"]
    except (httpx.HTTPError, ValueError, KeyError) as exc:
        raise unavailable() from exc


def check(*, ensure=False):
    info = call("GET", missing_ok=ensure)
    if info is None:
        call(
            "PUT",
            body={
                "vectors": {"dense": {"size": 384, "distance": "Cosine"}},
                "sparse_vectors": {"sparse": {"modifier": "idf"}},
            },
        )
        info = call("GET")
    params = info["config"]["params"]
    dense = params["vectors"].get("dense", {})
    if (
        dense.get("size") != 384
        or dense.get("distance") != "Cosine"
        or params.get("sparse_vectors", {}).get("sparse", {}).get("modifier") != "idf"
    ):
        raise unavailable()
    for name, kind in FIELDS.items():
        key = "metadata." + name
        field = info["payload_schema"].get(key)
        if field is None and ensure:
            call("PUT", "/index?wait=true", {"field_name": key, "field_schema": kind})
        elif not field or field["data_type"] != kind:
            raise unavailable()


def points(rows):
    return [
        {
            "id": str(row["id"]),
            "vector": vectors(row["page_content"]),
            "payload": payload(row),
        }
        for row in rows
    ]


def payload(row):
    metadata = {
        "tenant_or_org_id": str(row["org_id"]),
        "revision_id": str(row["source_id"]),
        "item_id": str(row["item_id"]),
        "chunk_id": str(row["id"]),
        "evidence_type": row["kind"],
        "recency": row["approved"].isoformat(),
        "status": "approved",
        "permission": row["permission"],
        "content_hash": row["digest"],
        "embedding_version": SPACE,
        **{k: row[k] for k in ("use_cases", "tech_stack", "region", "domain")},
    }
    if row["expires_at"]:
        metadata["expires_at"] = row["expires_at"].isoformat()
    return {"page_content": row["page_content"], "metadata": metadata}


def exact(field, value):
    return {"key": "metadata." + field, "match": {"value": str(value)}}


def index_revision(rows):
    check()
    if not rows:
        return
    for offset in range(0, len(rows), 32):
        call("PUT", "/points?wait=true", {"points": points(rows[offset : offset + 32])})
    verify_index(rows)


def verify_index(rows, restrictions=None):
    # Small local corpus. Detect missing or corrupt points before treating zero hits as a gap.
    for offset in range(0, len(rows), 64):
        batch = rows[offset : offset + 64]
        expected = {str(row["id"]): payload(row) for row in batch}
        found = call(
            "POST",
            "/points/scroll",
            {
                "filter": {
                    "must": [
                        *(restrictions or {}).get("must", []),
                        exact("tenant_or_org_id", settings.org_id),
                        {
                            "key": "metadata.revision_id",
                            "match": {
                                "any": sorted({str(r["source_id"]) for r in batch})
                            },
                        },
                        {"has_id": list(expected)},
                    ]
                },
                "with_payload": True,
                "with_vector": True,
                "limit": len(batch),
            },
        )["points"]
        if {p["id"]: p["payload"] for p in found} != expected:
            raise unavailable()
        for point in found:
            vectors_by_name = point.get("vector") or {}
            if (
                len(vectors_by_name.get("dense", [])) != 384
                or "sparse" not in vectors_by_name
            ):
                raise unavailable()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=["ensure"])
    parser.parse_args()
    check(ensure=True)
    check()
    result = vectors("checkout regression testing")
    if len(result["dense"]) != 384 or not result["sparse"]["indices"]:
        raise unavailable()
    print(
        f"{COLLECTION} ready · dense 384 cosine · sparse BM25 IDF · {len(FIELDS)} payload indexes"
    )

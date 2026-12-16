"""Read-only LangChain seller search. PostgreSQL resolves every displayed word."""

from collections import Counter
from datetime import UTC, datetime
from typing import Literal
from uuid import UUID, uuid4

from langchain_core.documents import Document
from langchain_core.retrievers import BaseRetriever
from pydantic import ConfigDict

from app import index
from app.core.evidence import normalized
from app.core.session import Problem
from app.core.settings import settings
from app.portfolio.store import Kind, approved
from app.prospects.schemas import Contract
from app.prospects.signals import eligible


class Pair(Contract):
    model_config = ConfigDict(str_strip_whitespace=False)
    signal_id: UUID
    signal_source_id: UUID
    passage: str
    url: str
    published_on: str | None
    signal_hash: str
    relation: Literal["stated_need", "possible_application"]
    use_case: str
    proof_id: UUID
    chunk_id: UUID
    revision_id: UUID
    revision: int
    kind: Kind
    seller: str
    title: str
    section: str
    excerpt: str
    start: int
    end: int
    content_hash: str
    dense_rank: int | None
    sparse_rank: int | None
    expires_at: datetime | None = None
    approved_at: datetime | None = None


class Search(Contract):
    id: UUID
    target_id: UUID
    reviewed_at: datetime
    retrieval: Literal["hybrid", "skipped_no_verified_need_or_event", "empty_catalog"]
    matches: list[Pair]
    gaps: list[str]
    generation: Literal["disabled"] = "disabled"
    model_calls: Literal[0] = 0
    configuration: str = index.SPACE + "/rrf60-k12-v1"


def any_of(field, values):
    return {"key": "metadata." + field, "match": {"any": values}}


def filters(target, tags, revisions, now):
    must = [
        index.exact("tenant_or_org_id", settings.org_id),
        any_of("revision_id", revisions),
        index.exact("permission", "external"),
        index.exact("status", "approved"),
        index.exact("embedding_version", index.SPACE),
        any_of("evidence_type", ["service", "case_study"]),
        any_of("region", normalized([*target.regions, "global"])),
        any_of("use_cases", tags),
        {"key": "metadata.recency", "range": {"lte": now.isoformat()}},
        {
            "should": [
                {"is_empty": {"key": "metadata.expires_at"}},
                {"key": "metadata.expires_at", "range": {"gt": now.isoformat()}},
            ]
        },
    ]
    if target.required_domains:
        must.append(any_of("domain", normalized(target.required_domains)))
    must.extend(
        index.exact("tech_stack", tech)
        for tech in normalized(target.required_technologies)
    )
    return {"must": must}


class SellerRetriever(BaseRetriever):
    restrictions: dict

    def _get_relevant_documents(self, query, *, run_manager):
        by_id = {}
        for branch, vector in index.vectors(query, query=True).items():
            hits = index.call(
                "POST",
                "/points/query",
                {
                    "query": vector,
                    "using": branch,
                    "filter": self.restrictions,
                    "limit": 12,
                    "with_payload": True,
                },
            )["points"]
            for rank, point in enumerate(hits, 1):
                payload = point["payload"]
                doc = by_id.setdefault(
                    point["id"],
                    Document(
                        id=point["id"],
                        page_content=payload["page_content"],
                        metadata={"fields": payload["metadata"], "score": 0.0},
                    ),
                )
                if payload != {
                    "page_content": doc.page_content,
                    "metadata": doc.metadata["fields"],
                }:
                    raise index.unavailable()
                doc.metadata[branch] = rank
                doc.metadata["score"] += 1 / (60 + rank)
        return sorted(by_id.values(), key=lambda d: -d.metadata["score"])


def compatible(row, target, tags, now):
    return (
        row["approved"] <= now
        and (not row["expires_at"] or row["expires_at"] > now)
        and set(row["use_cases"]).intersection(tags)
        and set(row["region"]).intersection(normalized([*target.regions, "global"]))
        and (
            not target.required_domains
            or set(row["domain"]).intersection(normalized(target.required_domains))
        )
        and set(row["tech_stack"]).issuperset(normalized(target.required_technologies))
    )


def resolve(row, signal, tags, doc):
    return Pair(
        signal_id=signal.id,
        signal_source_id=signal.source_id,
        signal_hash=signal.checksum,
        passage=signal.excerpt,
        url=signal.url,
        published_on=signal.published_on,
        relation="stated_need" if signal.kind == "need" else "possible_application",
        use_case=min(set(tags).intersection(row["use_cases"])),
        proof_id=row["proof_id"],
        chunk_id=row["id"],
        revision_id=row["source_id"],
        revision=row["revision"],
        kind=row["kind"],
        seller=row["publisher"],
        title=row["title"],
        section=row["section"],
        excerpt=row["wording"],
        start=row["start_pos"],
        end=row["end_pos"],
        content_hash=row["digest"],
        approved_at=row["approved"],
        expires_at=row["expires_at"],
        dense_rank=doc.metadata.get("dense"),
        sparse_rank=doc.metadata.get("sparse"),
    )


def search(db, account, target):
    now = datetime.now(UTC)
    signals = list(eligible(db, account["id"], target, now))
    if account["suppressed"]:
        raise Problem(409, "suppressed", "Account is suppressed.")
    rows = approved(db) if signals else []
    revisions = sorted(
        {str(r["source_id"]) for r in rows if r["index_state"] == "ready"}
    )
    best = {}
    if any(
        compatible(r, target, tags, now) and r["index_state"] != "ready"
        for r in rows
        for _, tags, _ in signals
    ):
        raise index.unavailable()
    if revisions:
        index.check()
        for signal, tags, expiry in signals:
            allowed = {
                str(r["id"]): r for r in rows if compatible(r, target, tags, now)
            }
            restrictions = filters(target, tags, revisions, now)
            index.verify_index(list(allowed.values()), restrictions)
            query = " ".join([signal.excerpt, target.service or "", *tags])
            docs = SellerRetriever(restrictions=restrictions).invoke(query)
            for doc in docs:
                row = allowed.get(doc.id)
                if not row or index.payload(row) != {
                    "page_content": doc.page_content,
                    "metadata": doc.metadata["fields"],
                }:
                    raise index.unavailable()
                priority = (
                    -doc.metadata["score"],
                    not set(row["domain"]).intersection(normalized(target.industries)),
                    -row["approved"].timestamp(),
                    doc.id,
                )
                if doc.id not in best or priority < best[doc.id][0]:
                    best[doc.id] = (
                        priority,
                        resolve(row, signal, tags, doc),
                        expiry,
                        row["expires_at"],
                    )
    matches = []
    counts = Counter()
    seen = set()
    expiries = []
    for _, pair, expiry, proof_expiry in sorted(
        best.values(), key=lambda entry: entry[0]
    ):
        identity = (
            pair.seller,
            pair.kind,
            pair.section,
            pair.content_hash,
            pair.use_case,
        )
        if identity in seen or counts[pair.revision_id] >= 2:
            continue
        seen.add(identity)
        matches.append(pair)
        counts[pair.revision_id] += 1
        expiries.append(min(expiry, proof_expiry or expiry))
        if len(matches) == 5:
            break
    mode = (
        "hybrid"
        if revisions
        else "empty_catalog"
        if signals
        else "skipped_no_verified_need_or_event"
    )
    gaps = []
    if not signals:
        gaps.append("no_eligible_signal")
    if not matches:
        gaps.append("no_matching_proof")
    elif not any(m.kind == "case_study" for m in matches):
        gaps.append("no_case_study")
    return Search(
        id=uuid4(),
        target_id=target.id,
        reviewed_at=now,
        retrieval=mode,
        matches=matches,
        gaps=gaps,
    ), min(expiries, default=None)


def recheck(db, result, account, target):
    now = datetime.now(UTC)
    if not result.matches:
        return
    facts = {s.id: (s, tags) for s, tags, _ in eligible(db, account["id"], target, now)}
    proofs = {r["proof_id"]: r for r in approved(db)}
    for pair in result.matches:
        row = proofs.get(pair.proof_id)
        if (
            pair.signal_id not in facts
            or not row
            or row["index_state"] != "ready"
            or not compatible(row, target, facts[pair.signal_id][1], now)
            or row["digest"] != pair.content_hash
            or facts[pair.signal_id][0].checksum != pair.signal_hash
            or (
                row["id"],
                row["source_id"],
                row["revision"],
                row["wording"],
                row["start_pos"],
                row["end_pos"],
                row["kind"],
                row["publisher"],
                row["expires_at"],
            )
            != (
                pair.chunk_id,
                pair.revision_id,
                pair.revision,
                pair.excerpt,
                pair.start,
                pair.end,
                pair.kind,
                pair.seller,
                pair.expires_at,
            )
            or pair.use_case not in row["use_cases"]
            or pair.use_case not in facts[pair.signal_id][1]
            or facts[pair.signal_id][0].excerpt != pair.passage
            or facts[pair.signal_id][0].source_id != pair.signal_source_id
        ):
            raise Problem(412, "stale", "Evidence changed. Refresh and retry.")

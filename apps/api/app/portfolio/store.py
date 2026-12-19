from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import ConfigDict

from app import index
from app.core.evidence import require
from app.core.settings import settings
from app.prospects.schemas import Contract

Kind = Literal["service", "case_study"]


class Chunk(Contract):
    model_config = ConfigDict(str_strip_whitespace=False)
    id: UUID
    ordinal: int
    section: str
    start: int
    end: int
    excerpt: str
    oversized: bool
    permission: Literal["external", "internal"] | None
    use_cases: list[str]
    expires_at: datetime | None


class Revision(Contract):
    id: UUID
    title: str
    publisher: str
    reference: str
    kind: Kind
    version: int
    revision: int
    created_at: datetime
    state: Literal["pending", "approved", "revoked", "superseded"]
    index_state: Literal["pending", "failed", "ready"]
    chunks: list[Chunk]


def read(db, source):
    row = require(
        db.execute(
            """SELECT s.id,i.title,i.publisher,i.reference,i.kind,s.revision,
        s.created_at,e.state,e.index_state,e.version,s.content FROM sources s
        JOIN items i ON (i.org_id,i.id)=(s.org_id,s.item_id)
        JOIN editions e ON (e.org_id,e.source_id)=(s.org_id,s.id)
        WHERE s.id=%s AND s.org_id=%s""",
            (source, settings.org_id),
        ).fetchone()
    )
    content = row.pop("content")
    spans = db.execute(
        """SELECT c.id,c.ordinal,c.section,c.start_pos AS start,c.end_pos AS end_pos,
        c.oversized,p.permission,coalesce(p.use_cases,'{}') AS use_cases,p.expires_at
        FROM chunks c LEFT JOIN proofs p ON (p.org_id,p.chunk_id)=(c.org_id,c.id)
        WHERE c.source_id=%s ORDER BY c.ordinal""",
        (source,),
    ).fetchall()
    for span in spans:
        span["end"] = span.pop("end_pos")
        span["excerpt"] = content[span["start"] : span["end"]]
    return Revision(**row, chunks=spans)


def approved(db, source=None):
    rows = db.execute(
        """SELECT c.*,s.content,s.digest AS source_digest,s.item_id,s.revision,i.kind,
        i.publisher,i.title,p.id AS proof_id,p.permission,p.wording,p.created_at AS approved,
        p.expires_at,p.use_cases,p.region,p.tech_stack,p.domain,e.index_state
        FROM chunks c JOIN proofs p ON (p.org_id,p.chunk_id)=(c.org_id,c.id)
        JOIN sources s ON (s.org_id,s.id)=(c.org_id,c.source_id)
        JOIN items i ON (i.org_id,i.id)=(s.org_id,s.item_id)
        JOIN editions e ON (e.org_id,e.source_id)=(s.org_id,s.id)
        WHERE c.org_id=%s AND e.state='approved' AND p.permission='external'
        AND (%s::uuid IS NULL OR s.id=%s)
        AND (p.expires_at IS NULL OR p.expires_at>clock_timestamp())""",
        (settings.org_id, source, source),
    ).fetchall()
    for row in rows:
        content = row.pop("content")
        start, end = row["start_pos"], row["end_pos"]
        excerpt = content[start:end]
        if (
            not 0 <= start < end <= len(content)
            or index.digest(content) != row["source_digest"]
            or index.digest(excerpt) != row["digest"]
            or excerpt != row["wording"]
            or row["oversized"]
        ):
            raise index.unavailable()
        row["page_content"] = (
            row["section"] + "\n" if row["section"] else ""
        ) + excerpt
    return rows

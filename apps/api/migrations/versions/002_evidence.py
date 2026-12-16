"""Immutable scoped sources and passages, decisions and retrieval history."""

from alembic import op

revision = "002_evidence"
down_revision = "001_accounts"
TABLES = {
    "items": """
        reference text NOT NULL, title text NOT NULL, publisher text NOT NULL,
        kind text NOT NULL CHECK(kind IN ('service','case_study')),
        UNIQUE(org_id,reference)""",
    "sources": """
        item_id uuid, prospect_id uuid, reference text NOT NULL, publisher text NOT NULL,
        content text NOT NULL, digest text NOT NULL, published_on date, revision int NOT NULL,
        CHECK(num_nonnulls(item_id,prospect_id)=1),
        FOREIGN KEY(org_id,item_id) REFERENCES items,
        FOREIGN KEY(org_id,prospect_id) REFERENCES prospects,
        UNIQUE(org_id,item_id,revision), UNIQUE(org_id,item_id,digest),
        UNIQUE(org_id,prospect_id,reference,digest),
        UNIQUE(org_id,id,prospect_id), UNIQUE(org_id,id,item_id)""",
    "editions": """
        item_id uuid NOT NULL, source_id uuid NOT NULL, version int NOT NULL DEFAULT 1,
        updated_at timestamptz NOT NULL DEFAULT now(),
        state text NOT NULL DEFAULT 'pending' CHECK(state IN ('pending','approved','revoked','superseded')),
        index_state text NOT NULL DEFAULT 'pending' CHECK(index_state IN ('pending','ready','failed')),
        UNIQUE(org_id,source_id), FOREIGN KEY(org_id,source_id,item_id) REFERENCES sources(org_id,id,item_id)""",
    "chunks": """
        source_id uuid NOT NULL, ordinal int NOT NULL, section text NOT NULL,
        start_pos int NOT NULL, end_pos int NOT NULL, digest text NOT NULL,
        oversized boolean NOT NULL, chunker text NOT NULL DEFAULT 'paragraph-v1',
        CHECK(start_pos>=0 AND end_pos>start_pos),
        UNIQUE(org_id,source_id,chunker,ordinal), FOREIGN KEY(org_id,source_id) REFERENCES editions(org_id,source_id)""",
    "proofs": """
        chunk_id uuid NOT NULL, wording text NOT NULL, use_cases text[] NOT NULL,
        region text[] NOT NULL, domain text[] NOT NULL, tech_stack text[] NOT NULL,
        permission text NOT NULL CHECK(permission IN ('internal','external')),
        expires_at timestamptz, UNIQUE(org_id,chunk_id),
        FOREIGN KEY(org_id,chunk_id) REFERENCES chunks""",
    "signals": """
        prospect_id uuid NOT NULL, source_id uuid NOT NULL, version int NOT NULL DEFAULT 1,
        updated_at timestamptz NOT NULL DEFAULT now(), reviewed_at timestamptz, reviewer uuid,
        kind text NOT NULL CHECK(kind IN ('event','need','profile','route')),
        state text NOT NULL DEFAULT 'pending' CHECK(state IN ('pending','verified','disputed','revoked')),
        use_cases text[] NOT NULL, attributes jsonb NOT NULL, conflict_group text,
        UNIQUE(org_id,source_id), FOREIGN KEY(org_id,reviewer) REFERENCES operators,
        FOREIGN KEY(org_id,source_id,prospect_id) REFERENCES sources(org_id,id,prospect_id)""",
    "review_events": """
        source_id uuid NOT NULL, decision text NOT NULL, reason text NOT NULL,
        FOREIGN KEY(org_id,source_id) REFERENCES sources""",
    "searches": """
        prospect_id uuid NOT NULL, target_id uuid NOT NULL, evidence_version int NOT NULL,
        catalog_version int NOT NULL, first_expiry timestamptz, result jsonb NOT NULL,
        FOREIGN KEY(org_id,prospect_id) REFERENCES prospects,
        FOREIGN KEY(org_id,target_id) REFERENCES targets""",
}


def upgrade():
    op.execute("ALTER TABLE prospects ADD COLUMN search_failed_at timestamptz")
    for table, fields in TABLES.items():
        op.execute(f"""CREATE TABLE {table} (
          org_id uuid NOT NULL, id uuid NOT NULL DEFAULT gen_random_uuid(), actor_id uuid NOT NULL,
          created_at timestamptz NOT NULL DEFAULT clock_timestamp(),
          PRIMARY KEY(org_id,id), FOREIGN KEY(org_id,actor_id) REFERENCES operators, {fields});
          ALTER TABLE {table} ENABLE ROW LEVEL SECURITY;
          ALTER TABLE {table} FORCE ROW LEVEL SECURITY;
          CREATE POLICY scoped ON {table} USING (org_id=nullif(current_setting('app.org',true),'')::uuid);
          CREATE POLICY retained ON {table} AS RESTRICTIVE FOR DELETE USING (false)""")
        if table not in ("editions", "signals"):
            op.execute(
                f"CREATE POLICY immutable ON {table} AS RESTRICTIVE FOR UPDATE USING (false)"
            )
    op.execute("""
        CREATE UNIQUE INDEX active_revision ON editions(org_id,item_id) WHERE state='approved';
        CREATE INDEX signal_scope ON signals(org_id,prospect_id,state,kind,reviewed_at);
        CREATE INDEX latest_search ON searches(org_id,prospect_id,created_at DESC);
    """)


def downgrade():
    op.execute("ALTER TABLE prospects DROP COLUMN search_failed_at")
    for table in reversed(TABLES):
        op.execute(f"DROP TABLE {table}")

"""Immutable initial outreach revisions and human decisions."""

from alembic import op

revision = "003_outreach"
down_revision = "002_evidence"


def upgrade():
    op.execute("""
    ALTER TABLE evaluations ADD CONSTRAINT evaluation_subject UNIQUE (org_id,prospect_id,id);
    CREATE TABLE drafts (
      org_id uuid NOT NULL, id uuid NOT NULL, actor_id uuid NOT NULL,
      prospect_id uuid NOT NULL, evaluation_id uuid NOT NULL,
      revision integer NOT NULL CHECK (revision > 0), previous_id uuid,
      rendered_hash text NOT NULL CHECK (rendered_hash ~ '^[0-9a-f]{64}$'),
      snapshot jsonb NOT NULL, created_at timestamptz NOT NULL DEFAULT clock_timestamp(),
      PRIMARY KEY(org_id,id), UNIQUE(org_id,prospect_id,id),
      UNIQUE(org_id,prospect_id,revision), UNIQUE(org_id,prospect_id,id,rendered_hash),
      FOREIGN KEY(org_id,actor_id) REFERENCES operators,
      FOREIGN KEY(org_id,prospect_id,evaluation_id) REFERENCES evaluations(org_id,prospect_id,id),
      FOREIGN KEY(org_id,prospect_id,previous_id) REFERENCES drafts(org_id,prospect_id,id),
      CHECK ((revision=1) = (previous_id IS NULL)),
      CHECK ((snapshot->>'rendered_hash'=rendered_hash AND snapshot->>'id'=id::text
          AND snapshot->>'evaluation_id'=evaluation_id::text AND
          snapshot->>'status' IN ('preview_only','human_review')) IS TRUE)
    );
    CREATE TABLE draft_approvals (
      org_id uuid NOT NULL, id uuid NOT NULL DEFAULT gen_random_uuid(), actor_id uuid NOT NULL,
      prospect_id uuid NOT NULL, draft_id uuid NOT NULL, rendered_hash text NOT NULL,
      created_at timestamptz NOT NULL DEFAULT clock_timestamp(),
      decision text NOT NULL DEFAULT 'approved' CHECK (decision='approved'),
      reason text NOT NULL DEFAULT 'Reviewer confirmed the exact copy and sources',
      PRIMARY KEY(org_id,id), UNIQUE(org_id,draft_id),
      FOREIGN KEY(org_id,actor_id) REFERENCES operators,
      FOREIGN KEY(org_id,prospect_id,draft_id,rendered_hash)
        REFERENCES drafts(org_id,prospect_id,id,rendered_hash)
    );
    """)
    for table in ("drafts", "draft_approvals"):
        op.execute(f"ALTER TABLE {table} ENABLE ROW LEVEL SECURITY")
        op.execute(f"ALTER TABLE {table} FORCE ROW LEVEL SECURITY")
        op.execute(f"""CREATE POLICY scoped ON {table}
            USING (org_id = nullif(current_setting('app.org',true),'')::uuid)""")
        op.execute(
            f"CREATE POLICY immutable ON {table} AS RESTRICTIVE FOR UPDATE USING (false)"
        )
        op.execute(
            f"CREATE POLICY retained ON {table} AS RESTRICTIVE FOR DELETE USING (false)"
        )


def downgrade():
    op.execute("DROP TABLE draft_approvals, drafts")
    op.execute("ALTER TABLE evaluations DROP CONSTRAINT evaluation_subject")

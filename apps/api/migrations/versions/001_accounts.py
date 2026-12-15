"""Scoped local operator, immutable target revisions, prospects and reviews."""

from alembic import op
from sqlalchemy import text

from app.core.settings import settings

revision = "001_accounts"
down_revision = None

TABLES = (
    "organizations",
    "operators",
    "targets",
    "prospects",
    "evaluations",
    "receipts",
)


def upgrade():
    op.execute("""
    CREATE TABLE organizations (
      org_id uuid PRIMARY KEY, name text NOT NULL, catalog_version int NOT NULL DEFAULT 0,
      suppression_policy text NOT NULL DEFAULT 'block', created_at timestamptz NOT NULL DEFAULT now()
    );
    CREATE TABLE operators (
      org_id uuid REFERENCES organizations, id uuid NOT NULL,
      active boolean NOT NULL DEFAULT true, can_review boolean NOT NULL DEFAULT true,
      created_at timestamptz NOT NULL DEFAULT now(), PRIMARY KEY(org_id,id)
    );
    CREATE TABLE targets (
      org_id uuid NOT NULL, id uuid NOT NULL DEFAULT gen_random_uuid(), actor_id uuid NOT NULL,
      created_at timestamptz NOT NULL DEFAULT now(), version int NOT NULL CHECK(version >= 0),
      regions text[] NOT NULL DEFAULT '{}', industries text[] NOT NULL DEFAULT '{}',
      service text, buyer_role text, use_cases text[] NOT NULL DEFAULT '{}',
      required_domains text[] NOT NULL DEFAULT '{}', required_technologies text[] NOT NULL DEFAULT '{}',
      rubric text NOT NULL DEFAULT 'v1', weights int[] NOT NULL DEFAULT '{1,1,1,1}'
        CHECK(weights = ARRAY[1,1,1,1]),
      PRIMARY KEY(org_id,id), UNIQUE(org_id,version), FOREIGN KEY(org_id,actor_id) REFERENCES operators
    );
    CREATE TABLE prospects (
      org_id uuid NOT NULL, id uuid NOT NULL DEFAULT gen_random_uuid(), actor_id uuid NOT NULL,
      created_at timestamptz NOT NULL DEFAULT now(), updated_at timestamptz NOT NULL DEFAULT now(),
      version int NOT NULL DEFAULT 1, evidence_version int NOT NULL DEFAULT 0,
      host text NOT NULL, display_name text NOT NULL, region_hint text, industry_hint text,
      suppressed boolean NOT NULL DEFAULT false, suppression_reason text,
      PRIMARY KEY(org_id,id), UNIQUE(org_id,host), FOREIGN KEY(org_id,actor_id) REFERENCES operators
    );
    CREATE TABLE evaluations (
      org_id uuid NOT NULL, id uuid NOT NULL, actor_id uuid NOT NULL, prospect_id uuid NOT NULL,
      created_at timestamptz NOT NULL DEFAULT clock_timestamp(), target_id uuid NOT NULL,
      evidence_version int NOT NULL, catalog_version int NOT NULL, first_expiry timestamptz,
      as_of date NOT NULL, ledger jsonb NOT NULL,
      PRIMARY KEY(org_id,id), FOREIGN KEY(org_id,actor_id) REFERENCES operators,
      FOREIGN KEY(org_id,prospect_id) REFERENCES prospects, FOREIGN KEY(org_id,target_id) REFERENCES targets,
      CHECK ((jsonb_array_length(ledger->'factors') = 4 AND
        ledger->'factors' @> '[{"key":"M"},{"key":"T"},{"key":"P"},{"key":"R"}]' AND
        ledger->'factors'->0->'points' IN ('0'::jsonb,'1'::jsonb) AND
        ledger->'factors'->1->'points' IN ('0'::jsonb,'1'::jsonb) AND
        ledger->'factors'->2->'points' IN ('0'::jsonb,'1'::jsonb) AND
        ledger->'factors'->3->'points' IN ('0'::jsonb,'1'::jsonb) AND
        ledger->'total' = to_jsonb((ledger->'factors'->0->>'points')::int +
          (ledger->'factors'->1->>'points')::int + (ledger->'factors'->2->>'points')::int +
          (ledger->'factors'->3->>'points')::int)) IS TRUE)
    );
    CREATE INDEX latest_review ON evaluations(org_id,prospect_id,created_at DESC);
    CREATE TABLE receipts (
      org_id uuid NOT NULL, id uuid NOT NULL DEFAULT gen_random_uuid(), actor_id uuid NOT NULL,
      created_at timestamptz NOT NULL DEFAULT now(), route text NOT NULL, key text NOT NULL,
      digest text NOT NULL, resource_id uuid, status int, result jsonb,
      PRIMARY KEY(org_id,id), UNIQUE(org_id,actor_id,route,key),
      FOREIGN KEY(org_id,actor_id) REFERENCES operators
    );
    """)
    for table in TABLES:
        op.execute(f"ALTER TABLE {table} ENABLE ROW LEVEL SECURITY")
        op.execute(f"ALTER TABLE {table} FORCE ROW LEVEL SECURITY")
        op.execute(f"""CREATE POLICY scoped ON {table}
            USING (org_id = nullif(current_setting('app.org',true),'')::uuid)""")
    for table in ("targets", "evaluations"):
        op.execute(
            f"CREATE POLICY immutable ON {table} AS RESTRICTIVE FOR UPDATE USING (false)"
        )
        op.execute(
            f"CREATE POLICY retained ON {table} AS RESTRICTIVE FOR DELETE USING (false)"
        )

    db = op.get_bind()
    params = {"org": str(settings.org_id), "actor": str(settings.operator_id)}
    for statement in (
        "SELECT set_config('app.org', :org, true)",
        "INSERT INTO organizations(org_id,name) VALUES(:org,'Local workspace')",
        "INSERT INTO operators(org_id,id) VALUES(:org,:actor)",
        "INSERT INTO targets(org_id,actor_id,version) VALUES(:org,:actor,0)",
    ):
        db.execute(text(statement), params)


def downgrade():
    for table in reversed(TABLES):
        op.execute(f"DROP TABLE {table}")

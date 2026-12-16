"""One mutable work item per account, immutable human evidence and decisions."""

from alembic import op

revision = "004_crm"
down_revision = "003_outreach"


def upgrade():
    op.execute("""
    CREATE TABLE opportunities (
      org_id uuid NOT NULL, id uuid NOT NULL DEFAULT gen_random_uuid(), actor_id uuid NOT NULL,
      prospect_id uuid NOT NULL, evaluation_id uuid,
      owner text NOT NULL CHECK (btrim(owner) <> ''),
      stage text NOT NULL DEFAULT 'research' CHECK(stage IN ('research','qualified','contacted','discovery','parked')),
      next_action text NOT NULL CHECK(btrim(next_action) <> ''), due_on date NOT NULL,
      created_at timestamptz NOT NULL DEFAULT clock_timestamp(),
      updated_at timestamptz NOT NULL DEFAULT clock_timestamp(),
      version int NOT NULL DEFAULT 1 CHECK(version>0),
      PRIMARY KEY(org_id,id), UNIQUE(org_id,prospect_id), UNIQUE(org_id,prospect_id,id),
      FOREIGN KEY(org_id,actor_id) REFERENCES operators,
      FOREIGN KEY(org_id,prospect_id) REFERENCES prospects,
      FOREIGN KEY(org_id,prospect_id,evaluation_id) REFERENCES evaluations(org_id,prospect_id,id),
      CHECK(stage IN ('research','parked') OR evaluation_id IS NOT NULL)
    );
    CREATE INDEX pipeline_stage ON opportunities(org_id,stage,due_on);
    CREATE INDEX pipeline_owner ON opportunities(org_id,owner,due_on);
    CREATE INDEX pipeline_due ON opportunities(org_id,due_on);
    ALTER TABLE draft_approvals ADD UNIQUE(org_id,prospect_id,draft_id);
    CREATE TABLE interactions (
      org_id uuid NOT NULL, id uuid NOT NULL DEFAULT gen_random_uuid(), actor_id uuid NOT NULL,
      prospect_id uuid NOT NULL, opportunity_id uuid NOT NULL, version int NOT NULL CHECK(version>1),
      channel text NOT NULL CHECK(channel IN ('email','phone','meeting')),
      direction text NOT NULL CHECK(direction IN ('inbound','outbound')),
      outcome text NOT NULL CHECK(outcome IN ('contact','reply','agreed','meeting_confirmed',
        'receipt','objection','follow_up_requested','deferred','opt_out','conflict','note')),
      occurred_at timestamptz NOT NULL, created_at timestamptz NOT NULL DEFAULT clock_timestamp(),
      note text NOT NULL CHECK(btrim(note) <> ''), draft_id uuid, resume_on date,
      corrects_id uuid, correction_reason text,
      PRIMARY KEY(org_id,id), UNIQUE(org_id,opportunity_id,id),
      UNIQUE(org_id,opportunity_id,version), UNIQUE(org_id,opportunity_id,corrects_id),
      FOREIGN KEY(org_id,actor_id) REFERENCES operators,
      FOREIGN KEY(org_id,prospect_id,opportunity_id) REFERENCES opportunities(org_id,prospect_id,id),
      FOREIGN KEY(org_id,opportunity_id,corrects_id) REFERENCES interactions(org_id,opportunity_id,id),
      FOREIGN KEY(org_id,prospect_id,draft_id) REFERENCES draft_approvals(org_id,prospect_id,draft_id),
      CHECK((corrects_id IS NULL)=(correction_reason IS NULL) AND corrects_id IS DISTINCT FROM id),
      CHECK((outcome='deferred')=(resume_on IS NOT NULL)),
      CHECK(outcome IN ('conflict','note') OR
        (outcome='contact' AND direction='outbound' AND draft_id IS NOT NULL) OR
        (outcome<>'contact' AND direction='inbound'))
    );
    CREATE INDEX interaction_order ON interactions(org_id,opportunity_id,occurred_at,version);
    CREATE TABLE stage_changes (
      org_id uuid NOT NULL, id uuid NOT NULL DEFAULT gen_random_uuid(), actor_id uuid NOT NULL,
      prospect_id uuid NOT NULL, opportunity_id uuid NOT NULL, previous text, stage text NOT NULL,
      expected_version int NOT NULL CHECK(expected_version>=0),
      version int NOT NULL CHECK(version=expected_version+1),
      reason text NOT NULL CHECK(btrim(reason) <> ''), evaluation_id uuid, draft_id uuid, interaction_id uuid,
      created_at timestamptz NOT NULL DEFAULT clock_timestamp(),
      PRIMARY KEY(org_id,id), UNIQUE(org_id,opportunity_id,version),
      FOREIGN KEY(org_id,actor_id) REFERENCES operators,
      FOREIGN KEY(org_id,prospect_id,opportunity_id) REFERENCES opportunities(org_id,prospect_id,id),
      FOREIGN KEY(org_id,prospect_id,evaluation_id) REFERENCES evaluations(org_id,prospect_id,id),
      FOREIGN KEY(org_id,prospect_id,draft_id) REFERENCES draft_approvals(org_id,prospect_id,draft_id),
      FOREIGN KEY(org_id,opportunity_id,interaction_id) REFERENCES interactions(org_id,opportunity_id,id),
      CHECK((expected_version=0)=(previous IS NULL)),
      CHECK(((stage='research' AND (previous IS NULL OR previous='parked')) OR
             (stage='parked' AND previous IN ('research','qualified','contacted','discovery')) OR
             (stage='qualified' AND previous='research' AND evaluation_id IS NOT NULL) OR
             (stage IN ('contacted','discovery') AND evaluation_id IS NOT NULL AND draft_id IS NOT NULL
               AND interaction_id IS NOT NULL AND ((stage='contacted' AND previous='qualified')
                 OR (stage='discovery' AND previous='contacted')))) IS TRUE)
    );
    ALTER TABLE drafts
      ADD COLUMN purpose text NOT NULL DEFAULT 'initial' CHECK(purpose IN ('initial','follow_up')),
      ADD COLUMN opportunity_id uuid, ADD COLUMN opportunity_version int, ADD COLUMN interaction_id uuid,
      ADD FOREIGN KEY(org_id,prospect_id,opportunity_id) REFERENCES opportunities(org_id,prospect_id,id),
      ADD FOREIGN KEY(org_id,opportunity_id,interaction_id) REFERENCES interactions(org_id,opportunity_id,id),
      ADD CHECK ((purpose='initial' AND opportunity_id IS NULL AND opportunity_version IS NULL AND interaction_id IS NULL)
        OR (purpose='follow_up' AND opportunity_id IS NOT NULL AND opportunity_version IS NOT NULL
          AND opportunity_version>0 AND interaction_id IS NOT NULL));
    CREATE INDEX draft_head ON drafts(org_id,prospect_id,purpose,revision DESC);
    """)
    for table in ("opportunities", "interactions", "stage_changes"):
        op.execute(f"""ALTER TABLE {table} ENABLE ROW LEVEL SECURITY;
        ALTER TABLE {table} FORCE ROW LEVEL SECURITY;
        CREATE POLICY scoped ON {table} USING (org_id=nullif(current_setting('app.org',true),'')::uuid);
        CREATE POLICY retained ON {table} AS RESTRICTIVE FOR DELETE USING (false)""")
        if table != "opportunities":
            op.execute(
                f"CREATE POLICY immutable ON {table} AS RESTRICTIVE FOR UPDATE USING (false)"
            )


def downgrade():
    # Downgrading populated history would turn follow-ups into initial copy.
    op.execute("""LOCK TABLE opportunities IN ACCESS EXCLUSIVE MODE;
        ALTER TABLE opportunities NO FORCE ROW LEVEL SECURITY;
        DO $$ BEGIN IF EXISTS (SELECT 1 FROM opportunities) THEN
          RAISE EXCEPTION 'Cannot discard CRM history'; END IF; END $$;
        ALTER TABLE drafts DROP COLUMN purpose, DROP COLUMN opportunity_id,
          DROP COLUMN opportunity_version, DROP COLUMN interaction_id;
        DROP TABLE stage_changes, interactions, opportunities;
        ALTER TABLE draft_approvals DROP CONSTRAINT draft_approvals_org_id_prospect_id_draft_id_key""")

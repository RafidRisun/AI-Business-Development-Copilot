# Day 5 · From research fit to a verified sales conversation

The examples below are synthetic. All scenario writes run in the private `bdtest` project. A reviewer confirms events in the exercise. The application cannot independently verify a mailbox or calendar. It has no delivery tool.

## A representative's working day

A **lead** is a possible account. Entering a URL gives us a **prospect** to research. A verified checkout expansion can make that prospect worth approaching. Opening an **opportunity** means a person accepts responsibility for the next step. In this MVP even a research-stage opportunity can be unqualified. A **customer** has bought something. We stop at discovery, so no stage indicates a sale.

A CRM is the shared record of these decisions. Consider a team in Dhaka working with a UK retailer. One rep checks the supplier route, another may later join a technical call. An owner, time, follow-up date and evidence trail tell the next person what has actually happened. Record the time of the event, including its offset. Arrange a convenient time with the buyer and review the Dhaka business date locally.

```mermaid
stateDiagram-v2
  [*] --> research: Operator assigns task
  research --> qualified: Current undisputed 4/4
  qualified --> contacted: Approved revision and logged contact
  contacted --> discovery: Verified agreement or confirmed meeting
  research --> parked: Reason
  qualified --> parked: Reason
  contacted --> parked: Reason
  discovery --> parked: Reason
  parked --> research: Reason and new task
```

Each arrow needs a separate confirmation. The [rules](../apps/api/app/crm/rules.py) describe the possible edges and then narrow them using current evidence. The [HTTP handler](../apps/api/app/crm/routes.py) accepts no stage on PATCH. A hidden or stale control in the browser cannot grant permission.

## How one action becomes a durable record

```mermaid
erDiagram
    PROSPECT ||--o| OPPORTUNITY : tracks
    PROSPECT ||--o{ EVALUATION : receives
    EVALUATION ||--o{ DRAFT : supports
    DRAFT ||--o| APPROVAL : receives
    OPPORTUNITY ||--o{ INTERACTION : records
    INTERACTION |o--o| INTERACTION : corrects
    APPROVAL |o--o{ INTERACTION : substantiates
    OPPORTUNITY ||--o{ STAGE_CHANGE : audits
    OPPORTUNITY |o--o{ DRAFT : scopes
    INTERACTION |o--o{ DRAFT : anchors
```

[Migration 004](../apps/api/migrations/versions/004_crm.py) makes the opportunity a mutable summary with an increasing version. A composite key includes the organization so a foreign account cannot supply a supporting draft. Row policies independently restrict visibility. PostgreSQL enforces one opportunity per prospect. Interaction and stage history have no application update or delete path. Corrections keep the original for audit and point to a single active predecessor. A correction can itself be corrected. Event time orders the remaining facts, with version resolving ties. An earlier event entered late cannot turn an old agreement into new consent.

A **transaction** makes related writes succeed or fail together. [Request receipts](../apps/api/app/core/session.py) handle a double click or a retry after the client loses a response. The same key, route, actor, body bytes and expected version can return the original result while current. A changed payload under that key conflicts. **Optimistic locking** handles a different problem. Two operators may have read the same opportunity and submitted independent commands.

```mermaid
sequenceDiagram
  participant A as Tab A
  participant B as Tab B
  participant API as FastAPI
  participant DB as PostgreSQL
  A->>API: Qualify v1 with key A
  B->>API: Qualify v1 with key B
  API->>DB: Reserve receipts and lock same prospect
  DB-->>API: First transaction sees v1
  API->>DB: Recheck fit, write v2, audit and receipt
  DB-->>A: Commit and return 201 through API
  DB-->>API: Waiting transaction now sees v2
  API-->>B: Roll back and return 412
```

Either tab can win. [The race test](../apps/api/tests/integration/test_crm.py) checks one research entry and exactly one qualification entry. Retrying the losing action with a fresh version automatically would bypass the operator's decision. Reload and inspect the new stage first.

## G02 · Fit, contact and discovery

1. The frozen GB retail scenario earns M, T, P and R. Create a research opportunity with an owner, action and due date. Confirm qualification. The latest review ID becomes the supporting evaluation.
2. Review the cited initial email. Approval proves the reviewer accepted those exact words. A forced move to contacted still returns 409. In the synthetic exercise record the external email as outbound, choose its approved revision and confirm the actual event time. A timestamp before approval is invalid.
3. Confirm contacted. Silence, a delivery receipt and a generic reply cannot establish an agreement. Record the positive inbound response agreeing to discussion. A confirmed meeting can supply the same support.
4. Prepare a direct follow-up. Inspect **Interaction** and **Seller evidence**. The local draft asks which questions to cover. The suggestion and approval leave the opportunity contacted. Confirm discovery separately. The version changes, so the old follow-up becomes historical.
5. In discovery, ask how the buyer tests a checkout change today, what constraints shape that process and who owns acceptance. Capture the answers as attributed statements. Avoid inferring a budget, urgency or product defect.

## Why follow-up needs different context

Retrieval-augmented generation means selecting trustworthy facts before composing a response. [Initial outreach](../apps/api/app/ai/outreach.py) uses one verified trigger and matching seller evidence. [Follow-up](../apps/api/app/ai/follow_up.py) additionally needs the conversation, the current stage and the next action. The seller passage comes from the scoped hybrid search already performed for the current review. The API rechecks its permission, version, text and offsets. Conversation facts are fetched by exact opportunity from PostgreSQL. Searching for a similar conversation could mix buyers.

The durable records are long-term memory. The short-term context is a fresh, disposable JSON envelope for this decision. Filter superseded records first. Require the latest effective event, latest outbound contact, applicable agreement and every open objection. Add recent events from the newest three only if they fit. Deduplicate by ID. Compression here means using a verified outcome, direction, channel, time, version and correction pointer. The free-text note stays in the local record. The task never sees a raw mailbox or a shared chat transcript.

| Part | Local ceiling | Example |
| --- | ---: | --- |
| Policy and schema | 800 | Select only known refs and reviewed templates |
| Task state | 800 | Profile, evaluation, stage, allowed destinations and requested task |
| Evidence | 2,400 | Required interaction facts and matching seller proof |
| Completion | 800 | Strict selection with no executable action |
| Total | 4,800 | Overflow fails closed |

The local counter measures UTF-8 bytes with JSON framing. A live tokenizer remains open under D7. [LangChain](../apps/api/app/ai/context.py) runs the isolated replay callable only when explicitly injected in tests. In normal use the deterministic selection goes through the same strict Pydantic and semantic checks. An extra send instruction, a wrong proof ID or an unsupported stage fails. The server renders at most 90 words and maps claims to the cited event or proof. Human approval revalidates the exact revision and hash.

## Objections, timing and G10

| Input | Next best action | Common mistake |
| --- | --- | --- |
| An objection follows agreement | Ask what needs clarification. Check for renewed agreement before discovery. | Treating a prior yes as current despite a newer concern |
| “Contact us next month” | Verify an exact date. Record a deferral. If timing is unclear, record a conflict pending clarification. | Guessing a day or allowing a reminder before the agreed date |
| G10 has 4/4, prior contact and a verified opt-out | Stop contact, preserve the explanation and consider parking. | Treating fit or later silence as permission |
| Two opt-outs, one corrected | Keep suppression until every applicable opt-out is explicitly corrected. | Clearing a global flag after one correction |

The G10 API exercise reuses the synthetic G02 evidence pattern with a separate host and tenant. It checks the shortlist, blocked follow-up, invalidated approval, refused discovery and retained timeline. Parking and reopening cannot restore permission. The deferral exercise checks a future date and the inclusive resume boundary. An expired review or withdrawn proof still blocks copy on that date.

## Pipeline management and practice

Start with overdue active tasks, then today's commitments. Filter by owner to plan handoffs. Counts tell you the current workload. A conversion rate would require a defined cohort, a time window and confirmed transitions. A dashboard snapshot alone cannot supply that denominator. Export uses the same filters and excludes private notes. Inspect score status before relying on a blank score.

**Exercise.** In the isolated scenario, predict the allowed stage and opening after replacing an agreed reply with a delivery receipt. Read `test_correction_and_contact_citation` and compare your prediction. Then explain why a correction removing the original outbound contact blocks follow-up entirely.

Use the [test commands](../AGENTS.md#test-and-evaluate) to start the private stack. The following commands rerun just the CRM checks and the browser workflow. Expect the API tests to create new isolated organizations. Chromium runs inside the web container and downloads a synthetic CSV there.

```powershell
docker compose -p bdtest -f compose.test.yaml exec -T api python -m pytest -q tests/unit/test_crm.py tests/integration/test_crm.py
docker compose -p bdtest -f compose.test.yaml exec -T web npm run test:e2e -- pipeline.spec.ts
```

Use the documented test teardown afterward. Do not enter synthetic interactions into development.

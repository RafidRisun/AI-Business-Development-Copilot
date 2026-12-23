# System architecture

**Boundary** — Next.js presents decisions. FastAPI owns authorization, workflows and writes. LangChain selects from bounded evidence. PostgreSQL is authoritative. Qdrant indexes approved seller knowledge and can be rebuilt from PostgreSQL.

## Components

```mermaid
flowchart LR
    User["BD representative"] --> Web["Next.js App Router"]
    Web -->|"Server actions and typed REST"| API["FastAPI"]
    API -->|"Discover only · bounded HTTPS reads"| Public["Public job, project, tender and company feeds"]
    API --> Domain["Portfolio, prospect, review, draft and CRM services"]
    Domain -->|"Transactions and revisions"| PG[("PostgreSQL")]
    Domain --> Index["Chunk and index service"]
    Index -->|"Dense and sparse vectors"| Q[("Qdrant")]
    Domain --> Orchestrator["LangChain task coordinator"]
    Orchestrator -->|"Verified prospect facts"| PG
    Orchestrator -->|"Filtered seller search"| Q
    Orchestrator -->|"Bounded task"| Local["Local templates or isolated replay"]
    Local --> Guard["Strict Pydantic and evidence checks"]
    Guard -->|"Validated selections only"| Domain
    PG -->|"Exact account history"| Domain
    User -->|"Explicit confirmation"| Gates["API stage and approval checks"]
    Gates -->|"Versioned transaction"| PG
```

| Planned module | Owns | Constraint |
| --- | --- | --- |
| `apps/web/src/app/{portfolio,prospects,pipeline}` | Server-rendered lists, prospect detail, score and citation panels, draft editor, CRM actions | Use server-side FastAPI requests with request-scoped identity. Disable shared caching of account data. Never expose provider keys. |
| `apps/api/app/core` | Settings, operator identity, request IDs, DB sessions, idempotency and errors | Obtain organization and operator from the trusted session. Reject client-supplied scope. |
| `portfolio`, `prospects`, `index` | Document revisions, evidence review, canonical hosts, chunking, indexing and repair | Source URLs are references only. No network fetching of user URLs. |
| `reviews`, `drafts`, `crm` | Eligibility, score ledger, approval rules, transition guards, interactions and CSV | Domain services alone mutate business state. No model or browser calculation is authoritative. |
| `ai` | LangChain retrieval, context builders, typed generation, citation resolution and output checks | Separate task calls with no autonomous tools, persistent chat memory or write access. |

Backend modules above live in `apps/api/app/`. Keep Pydantic contracts at the API boundary and generate or check the TypeScript types against FastAPI OpenAPI.

## Lifecycle

**Intake.** Save the immutable source text and hash first. Reject binary input and oversized files. A reviewer associates proof with its owner, permitted use, tags and exact span. Prospect excerpts become verified signals in PostgreSQL. Seller approval creates a pending index revision. The synchronous indexer upserts stable chunk IDs and verifies the expected count before marking the revision ready. Retry from the persisted pending or failed revision. No background broker is needed for ten accounts.

**Replacement.** On reviewer approval of a replacement, retire the old revision in PostgreSQL immediately. Reject old point IDs even if Qdrant cleanup fails. Retry cleanup separately. Withhold reviews that depend on a pending replacement. Rebuild a changed embedding space in a new collection and switch the configured collection only after parity checks.

```mermaid
sequenceDiagram
    actor Rep as Operator
    participant UI as Next.js
    participant API as FastAPI
    participant DB as PostgreSQL
    participant AI as LangChain
    participant V as Qdrant
    Rep->>UI: Request account review
    UI->>API: POST review with idempotency key
    API->>DB: Read target, verified signals and revision stamps
    API->>API: Resolve market, trigger, route and evidence gaps
    alt No eligible event or need
        API->>API: Mark proof missing and skip model calls
    else Eligible use case
        API->>AI: Request solution matching
        AI->>V: Filter scope and search dense plus sparse
        V-->>AI: Candidate chunk IDs and ranks
        AI->>DB: Resolve active chunks and approved spans
        AI-->>API: Validated matching evidence or explicit gap
        API->>API: Compute proof and complete the four-factor ledger
        API->>AI: Request explanation from frozen ledger
        AI-->>API: Cited selections and questions for research
    end
    API->>DB: Recheck revisions and commit evaluation atomically
    API-->>UI: Brief, factor reasons, sources, gaps and allowed actions
    Rep->>UI: Request draft or confirm a CRM action separately
```

**Ordering.** Match before final scoring. Compute P from verified, tag-compatible retrieved pairs independently of the model's ranking. The LLM can choose how to explain results. Validated deterministic facts and the ledger still render when the model is unavailable, with generation explicitly marked unavailable. A failed retrieval never becomes a negative fit score.

**Changes.** Snapshot the target, prospect evidence, seller catalog version, rubric, retrieval configuration and review date. Recheck at write time without holding a transaction open across inference. Re-evaluate validity on reads, draft generation, approval, CSV export and stage changes. Reject stale actions with the affected IDs. Follow-ups additionally bind to the opportunity version and latest interaction. See [data model](data-model.md) and [context rules](context-engineering.md).

## REST surface

All business routes have prefix `/v1`. All writes require a session and `Idempotency-Key`. Mutations of existing records also require `If-Match` with the version returned by the last read. A successful new resource returns 201, other successes return 200. Repeating the same key and payload returns the original result subject to current authorization and freshness. A changed payload with the same key returns 409.

| Method and route | Input → result |
| --- | --- |
| `GET /target`, `PUT /target` | Read or version the market, industry, use cases, buyer role, mandatory technology filters and rubric. |
| `GET /portfolio`, `GET /portfolio/{revision_id}`, `POST /portfolio` | List status, inspect spans, or submit UTF-8 text/Markdown up to 1 MiB with title, kind, owner and source reference → reviewable revision. |
| `POST /portfolio/{revision_id}/decision`, `POST /portfolio/{revision_id}/reindex` | Approve spans and tags, revoke with reason, or retry approved content → current indexing state. |
| `GET /prospects`, `POST /prospects`, `GET /prospects/{id}` | Filter by region, industry, minimum fit, freshness and review state, resolve a host, or read the brief, citations and current actions. |
| `POST /prospects/{id}/signals`, `POST /signals/{id}/decision` | Public URL, excerpt, source date, fact type, tags and span → pending signal. Human verifies, disputes or revokes with a reason. |
| `POST /prospects/{id}/reviews` | Target version and as-of time fixed by server → saved fit evaluation, matches and evidence gaps. |
| `POST /prospects/{id}/drafts`, `GET /drafts/{id}` | Current evaluation, buyer role, tone and purpose, plus opportunity for follow-up → preview, reviewable draft or reason for refusal. |
| `POST /drafts/{id}/revisions`, `POST /drafts/{id}/approve` | Edit approved slots or choose alternate wording and revalidate → new version. Approve the exact version after manual source review. |
| `GET /opportunities`, `POST /opportunities`, `PATCH /opportunities/{id}` | Filter by stage, owner and due date, create once per prospect, or update owner and next task. No stage field on PATCH. |
| `GET /opportunities/{id}`, `POST /opportunities/{id}/interactions`, `POST /opportunities/{id}/transitions` | Inspect history, save an operator-confirmed interaction and signal, or apply a [permitted transition](PRD.md#crm-rules) with reason and supporting IDs in one transaction. |
| `GET /pipeline.csv` | Same filters and authorization as the dashboard. Export host, owner, stage, score status, current score, next action, due date and public evidence URLs. Escape spreadsheet formula prefixes. |

Errors expose `code`, safe `message`, `request_id`, `retryable` and field-level gaps. Use 401 for missing identity, 403 for denied action, 404 for unknown or foreign IDs, 409 for duplicates or invalid transitions, 412 for stale versions and 422 for invalid requests. An evidence-based refusal is a typed business result with no draft body.

## Failures and diagnostics

| Condition | Behavior |
| --- | --- |
| PostgreSQL unavailable | Readiness fails. Return 503. Never authorize or serve evidence from the vector index alone. |
| Qdrant or embedder unavailable, index incomplete | Return 503 on affected reviews. Preserve the last evaluation as historical. Intake, CRM history and retry remain available. Zero results from a healthy scoped search are a genuine evidence gap. |
| Sparse branch unavailable | Allow dense search only when explicitly enabled and tested. Expose retrieval mode, preserve identical filters and record the degradation. Default is fail closed. |
| Model timeout or invalid output | Cap each call at 15 s and the review at 45 s. Allow one retry within budget for transient failures or a schema repair using the same evidence. Discard ungrounded content. Render the validated ledger without AI prose, or return 503 for generation. |
| Version changed mid-run | Discard generated content and return 412. A fresh request must assemble a new context. Never retry CRM writes with a new key automatically. |

Emit structured events for intake, verification, indexing, retrieval, model calls, evidence rejection, approval and transitions. Correlate request/run IDs, opaque scope IDs, prompt/schema/model/index versions, retrieval count and mode, elapsed time, tokens, retry count, missing-factor codes and refusal reason. Keep raw source text, prompts, emails, secrets and full URLs out of telemetry. Store evidence manifests and approval history in scoped PostgreSQL records.

Track p50/p95 review latency, zero-hit rate, schema errors, grounding rejections, stale approvals blocked and index failures. `GET /health/live` checks the process. `GET /health/ready` reports DB and migration readiness plus separate index and model capability states. Only a healthy core can serve CRM reads.

## Discover

The local homepage opens `/discover`. The browser gets same-origin, uncached JSON from `/discover/feed`. The Next.js server authenticates to `GET /v1/discover?everywhere=false` with the existing operator credential. No search input can choose a URL. The API checks reviewer access, reads the current target and approved seller passages, then ends that transaction before making concurrent HTTPS requests. It rechecks access and target version and rereads the eligible catalog and suppressed hosts after the requests. No matching profile or portfolio data is cached.

- [Himalayas](https://himalayas.app/docs/remote-jobs-api) supplies one recent results page. Preserve the public application link. Show contract roles with projects.
- [Freelancer](https://www.freelancer.com/about/apiterms) supplies up to 100 active public projects. Exclude local-only, closed and private listings. Use listing links for verification and applications.
- [YC-OSS](https://github.com/yc-oss/api) supplies active and public businesses and website addresses. Show the YC profile as the source.
- [Find a Tender](https://www.gov.uk/government/publications/open-contracting) supplies up to 100 recent UK tender releases. Require an active notice, future deadline and a domain on the matching buyer party. Contains public sector information licensed under the Open Government Licence v3.0.

Remote searches use only fixed broad categories and supported country codes. Filter other terms locally. A visible tab checks every 15 minutes and on returning to it. Public feed results are cached in process for 15 minutes, or one hour for the directory. Refresh reruns the local comparison. No scheduler runs when the page is closed. A failure is surfaced independently and retried after a cooldown. Redirects are disabled and feed reads are bounded to 16 MiB and 12 seconds. Test mode disables external access.

Filter out expired notices, future or over-90-day-old posts, and suppressed company domains. Respect required domain and technology terms. Directory suggestions must match a selected sector when one is specified. A tender must share a service term when one is specified. A buyer title alone cannot qualify a job or project when the operator has provided skills or approved material. Ignore employment and billing labels when matching skills.

Prefer shared service and approved portfolio words over industry and buyer terms, with a region preference and a bonus for open tenders. Keep up to 30 per kind, deduplicating by source URL or company host. Directory entries have no event date. Search order has no bearing on the four-point score or on contact permission.

## Local runtime contract

Use the [root commands](../AGENTS.md). Compose builds Python 3.12 and Node 24 images with locked dependencies. Use `apps/api` and `apps/web` as their respective working directories. Web scripts map to ESLint, TypeScript with no emit, Next.js build, Vitest single-run and Playwright. Bind local web and API ports to loopback. Keep DB and Qdrant internal. The Next.js server forwards a server-only operator credential. FastAPI maps it to the configured operator and organization. This single-user mode must refuse public deployment. Verify same-origin mutations. Production authentication and hosting require a separate decision.

The checked-in `.env.example` documents `APP_ENV`, `ORG_ID`, `OPERATOR_ID`, `OPERATOR_TOKEN`, `DATABASE_URL`, `QDRANT_URL`, `API_INTERNAL_URL`, `LLM_BASE_URL`, `LLM_MODEL`, `LLM_API_KEY` and `ALLOW_DENSE_FALLBACK=false`. Use local secrets outside version control. With no approved provider, disable generation visibly. Exercise deterministic replay only in the isolated test manifest. Never transmit restricted seller or interaction text to a provider without authorization.

### Day 7 offline deadlines

Only a test process can inject a synchronous callable into LangChain. A raised timeout or a return at or beyond the 15-second monotonic deadline yields `unavailable`. Malformed output within budget yields `invalid`. Neither path runs a second composition using templates. A failed outreach request returns 503 without saving a revision. The existing scorecard remains readable. This elapsed-time check cannot interrupt a blocked callable. The live transport and review-wide timeout policy above remain pending D7.

### Day 6 isolated evaluation

Only the CLI `python -m app.evals --mode replay` accepts the synthetic fixture set. It requires the test environment, test identity, mounted scenarios and no configured LLM variables. The existing private test network contains the database and vector service. A separate process uses FastAPI TestClient, fresh organization scopes and a run-specific collection. Only that process temporarily supplies recorded responses or observes the Qdrant transport. Normal requests have no evaluation mode or dense fallback. See the [protocol](../evals/scenarios/README.md).

A current, verified profile outside the target can appear in the manifest for list filtering without supporting M. Draft revalidation accepts that exact exclusion only for a non-supporting profile with M missing. The initial request returns HTTP 200 with a missing-evidence refusal and no copy. Changed versions, revoked permission or expired evidence still invalidate the review and yield 412.

### Day 5 implementation

Readiness requires `004_crm`. The local application keeps model transport disabled. Next.js serves `/pipeline` and `/pipeline/[id]`. Its export route forwards the same filter allowlist using server-only credentials and returns an uncached attachment. The account response exposes `opportunity_id` and `suppressed`. Suppression independently excludes the account from ranking while preserving its fit explanation.

| Route under `/v1` | Inputs and observable behavior |
| --- | --- |
| GET opportunities | Optional exact stage, owner and due category (`overdue`, `today`, `upcoming`, `paused`). Return ordered items, owner choices, stage counts before stage filtering and today's Dhaka date. |
| POST opportunities | Existing prospect UUID, owner label, next_action, due_on and confirmed true. Return 201, equivalent existing record 200, conflicting assignment 409. No automatic creation from a review. |
| GET opportunities/{id} | Return the task, freshness, permitted stages, timeline, audit history, approved initial ID, follow-up projection and any blocking reason. |
| PATCH opportunities/{id} | Supply at least one of owner, next_action or due_on. No null resets. Returns 200. |
| POST opportunities/{id}/interactions | Channel, direction, outcome, occurred_at with offset, verified true and note. Optional approved draft, resume date and correction pair. Return 201 with updated opportunity. |
| POST opportunities/{id}/transitions | Stage, confirmed true and reason. Reopening requires new action and date. API resolves supporting IDs under lock. Return 201 with updated opportunity. |
| POST prospects/{id}/drafts | For `purpose=follow_up`, add opportunity_id and use its version in If-Match. Keep evaluation_id, current role and tone. A business refusal returns 200 with no copy. The existing revision and approval routes use the draft revision. |
| GET pipeline.csv | Share the board projection. Emit UTF-8 with BOM, standard CSV quoting, guarded spreadsheet prefixes, status and current evidence URLs. Never export interaction notes. |

Every write reserves a receipt and checks the reviewer. The common lock order is organization then prospect. A writer holds the prospect lock while checking the opportunity version and committing task, event, suppression and receipt changes. A second writer waits, reads the new version and fails with 412 if stale. An identical retry must still match the current projection. Reads use shared locks. The local dashboard checks each account individually, which suits the ten-account scope. Batch and paginate before larger deployments.

### Day 4 implementation (historical)

The local operator can request **reviewed templates** independently of live generation. No provider endpoint, external action or CRM mutation is wired. Readiness requires `003_outreach` and continues to report `model=disabled`. The private tests can pass a callable directly to the task. HTTP clients cannot supply model responses.

| Route under `/v1` | Local initial-outreach contract |
| --- | --- |
| `GET /prospects/{id}/drafts` | Read the current target role, evaluation ID, eligibility reason and latest projected revision. The page checks that its review ID agrees. |
| `POST /prospects/{id}/drafts` | Supply the account version, evaluation ID, purpose `initial`, exact target role and tone. A 201 creates a preview or reviewable draft. A 200 refusal carries the evaluation ID as receipt resource, revision zero, reason, gaps and null copy. No draft is inserted. |
| `GET /drafts/{id}` | Read that revision with current status. Historical responses retain decision time and hash but withhold copy and source details. |
| `POST /drafts/{id}/revisions` | Supply the draft revision in `If-Match` and the alternative tone. Recompose from current sources. The 201 response has a new ID and revision and no approval. |
| `POST /drafts/{id}/approve` | Supply the draft revision, `reviewed=true` and the exact rendered hash. Return 200 after recording a human decision. |

Writes check the active reviewer, reserve a receipt, lock the organization for shared access and serialize by prospect. Reads take shared locks. Recheck the latest scorecard, suppression, catalog, target, signal versions, spans, identity, proof permissions, expiry and index readiness in PostgreSQL. Reuse the scoped hybrid results of the current review. A new vector search requires a new review. Approval additionally rerenders the selections and checks the hash. A new evaluation supersedes the old draft even if its score is unchanged.

A stale write or retry returns 412. Duplicate initial creation, an unchanged revision or preview approval returns 409. Wrong role and unrecognized edits return 422. Task overflow and invalid or unavailable replay produce 503 without usable copy. The Next.js server binds version and hash to the form and refetches on navigation. A local reviewer can approve the displayed copy only by confirming the checkbox. A decision records no external contact.

### Day 3 implementation

`POST /v1/prospects/{id}/reviews` now writes one immutable evaluation for every successful review. Existing Day 2 searches are historical. FastAPI resolves the target, account and catalog, runs scoped search, prepares matching, computes the four factors and prepares qualification. It checks the operator, locked versions, suppression, evidence identities and expiry again before saving. Expiry and a UTC date change during review produce 412. An index failure still produces 503 and makes the previous report historical. Historical responses omit seller matches.

`GET /v1/prospects` accepts `region`, `industry`, `min_fit` (0–4), `status` (current, stale, unreviewed) and `freshness` (recent, no_event). Evidence filters use current evaluations only. Market and industry use case-insensitive exact values from a fresh verified profile. Freshness refers to an eligible trigger. Current rows sort by score descending, event date descending with absent dates last, then host ascending. The first three eligible results receive ranks 1–3 after filtering. Park recommendations, conflicts and historical or unevaluated rows stay outside the shortlist. Scores describe research fit only.

The local path uses real LangChain retrieval and deterministic templates. Both task envelopes are prepared only with relevant inputs. A callable can supply JSON through LangChain only in isolated tests. No live transport is configured. The existing request transaction includes local retrieval and optional synchronous test replay. Move any future remote inference outside the write transaction and implement the timeout and retry policy above before enabling a provider. Keep the final version checks.

### Day 2 implementation (historical)

The test manifest migrates and ensures the collection before serving requests. The development stack uses the explicit setup commands in [AGENTS](../AGENTS.md). Readiness reports the core migration and operator separately from Qdrant reachability and collection schema. The setup command also runs both local encoders. A review checks completeness for its eligible passages. Search fails closed on missing vectors, transport failure or an incompatible collection. No dense fallback is enabled.

FastAPI uses session-derived scope throughout. The web server strictly decodes a UTF-8 file and submits JSON with `reference` (the filename), `title`, `publisher`, `kind` and `text`. Uploading the same content at the same reference returns the existing revision. A changed file under the same seller, title, kind and filename is a pending replacement. Inspection returns the revision version, zero-based passage ordinals and exact spans.

- Approve with `action=approve`, `spans` (ordinals), `region` and `use_cases` arrays. Optional fields are `domain`, `tech_stack` and a timezone-aware `expires_at`. The reviewer confirms each selected passage and its heading for external use. Unselected passages remain internal. Revoke with `action=revoke` and a reason. Reindex an approved revision with an empty object. Each write uses the current revision version and a fresh idempotency key.
- The approval transaction publishes the switch, decision, receipt and pending state before embedding. After the upsert, a scoped point check verifies named vectors and payloads. The final update requires the same active revision and version. Failure leaves a visible retry action. Revoked and superseded vectors can remain physically present. Their IDs leave the allowlist immediately. There is no automatic garbage collection.
- `GET /v1/prospects/{id}/signals` lists captured passages. POST to the same path with the account version. Review a signal using its own version, an action of `verify`, `dispute` or `revoke`, and a reason. Refresh the prospect version before running a review. Verification requires an exact canonical host match. No fetch occurs.
- Once the prospect has reviewed evidence, POST review returns a `Search` with candidates, gaps and branch ranks. The server rechecks operator permission, target, account, catalog and current proof before saving. A failed search returns retryable 503, invalidates previous results and leaves the request key retryable. A successful empty search is a gap. The website-only path retains the Day 1 `Review` contract. The web types are generated from OpenAPI.

### Day 1 implementation

The local stack uses a loopback-only Next.js server and API, with PostgreSQL and Qdrant reachable by service name only inside Compose. Run `setup.ps1` once to generate a private local identity and distinct database passwords. The bootstrap SQL creates a non-superuser without RLS bypass. Alembic sets up forced row-level policies, the initial organization and operator, and empty target revision 0. Keep the same identity and database configuration with the volume. The local role owns the tables for migrations. Split migration ownership from runtime access before any shared deployment.

`GET /v1/target` returns the current version. Send that integer as `If-Match` when saving a new target. An empty JSON object is a valid empty profile. `POST /v1/prospects` accepts only `website`, discards URL details and returns 201 or the existing account with 200. A review is a new immutable resource. Send the prospect version in `If-Match` and an empty JSON object. The server locks the account and organization, reads the current target and records the decision. The ledger uses the server's UTC date. The UI displays dates in Dhaka.

For each write the server reserves a scoped receipt in the transaction. Retry with identical body bytes, version and key. A different request using that key returns 409. A target change makes earlier evaluations historical. The UI never substitutes a failed read with an empty list. The index capability is `not_configured` even when Qdrant is reachable. Generation stays disabled, including if local model settings are provided.

To refresh the generated API types while the isolated API is running, use the web image to read its OpenAPI document.

```powershell
docker compose -p bdtest -f compose.test.yaml run --rm --no-deps -v "${PWD}/apps/web/src/lib:/types" web npx openapi-typescript http://api:8000/openapi.json -o /types/schema.ts
```

Implementation references include [LangChain's Qdrant integration](https://docs.langchain.com/oss/python/integrations/vectorstores/qdrant), [FastAPI response validation](https://fastapi.tiangolo.com/tutorial/response-model/) and [Next.js App Router setup](https://nextjs.org/docs/app/getting-started/installation).

# Data model and validation contracts

PostgreSQL owns the records, source text, approvals and business decisions. Qdrant is a derived index of seller chunks. Fetch verified prospect facts and interactions by exact account ID from PostgreSQL for the ten-account MVP.

## Discovery responses

`GET /v1/discover` uses the existing organization, operator, target, portfolio and prospect tables. It introduces no durable records. The response contains the current target, eligible passage count, use case mismatch flag, individual source status and ranked suggestions. A suggestion identifies a job, project or client, display text, original source link, disclosed terms, dates, shared words and optional links to an approved paragraph and existing prospect. A null deadline means unknown. The directory supplies no publication date.

Only the explicit Add to Prospects action posts a website to the existing idempotent creation route. No listing becomes a signal, source revision, verification, application or opportunity.

## Relationships

```mermaid
erDiagram
    Organization ||--o{ TargetProfile : configures
    Organization ||--o{ PortfolioItem : owns
    PortfolioItem ||--o| CaseStudy : extends
    PortfolioItem |o--o{ SourceRevision : versions
    SourceRevision ||--o{ PortfolioChunk : contains
    PortfolioChunk ||--o{ ProofAtom : supports
    Organization ||--o{ ProspectCompany : researches
    ProspectCompany |o--o{ SourceRevision : documents
    ProspectCompany ||--o{ EvidenceSignal : has
    SourceRevision |o--o{ EvidenceSignal : grounds
    ProspectCompany ||--o{ FitEvaluation : receives
    TargetProfile ||--o{ FitEvaluation : governs
    FitEvaluation ||--o{ OutreachDraft : informs
    ProspectCompany ||--o| CrmOpportunity : tracks
    CrmOpportunity ||--o{ Interaction : records
    Interaction |o--o{ EvidenceSignal : verifies
    CrmOpportunity ||--o{ StageChange : audits
    FitEvaluation |o--o{ TaskRun : explains
    TaskRun ||--o{ RunEvidence : permits
    EvidenceSignal |o--o{ RunEvidence : cites
    ProofAtom |o--o{ RunEvidence : cites
    OutreachDraft ||--o| DraftApproval : receives
```

The two possible owners of a source revision are exclusive. Public evidence has a prospect source revision. Interaction evidence has an interaction instead. These alternatives are enforced by checks on the nullable foreign keys.

## PostgreSQL

Every scoped record carries `tenant_or_org_id UUID`, `id UUID`, `created_at timestamptz` and actor ID. Use composite foreign keys including organization, plus prospect ID for children referencing an account's records. Use row-level policies with transaction-local organization scope and a non-bypass application role. Deny access with missing scope. Mutable heads have `version integer` and `updated_at`. Times are UTC, business dates are `date`. Use constrained text enums and UUID foreign keys unless noted.

| Entity | Required fields and invariants |
| --- | --- |
| Organization, Operator | Organization has name, catalog version and suppression policy. Operator belongs to the organization and has an active flag and review permission. Local demo maps one server credential to one operator. |
| TargetProfile | Immutable version, allowed regions, industries, use-case tags, optional required domains and technologies as text arrays, one buyer role, rubric version and four integer weights. One current profile per organization. |
| PortfolioItem | Stable seller item, title, kind `service / case_study`, owner organization, active revision ID nullable. Catalog changes increment the organization version. |
| CaseStudy | Unique portfolio item ID of kind `case_study`, attribution label, allowed disclosure and structured challenge, approach and outcome **proof references** per revision. No unreferenced outcome metrics. |
| SourceRevision | Exactly one of portfolio item ID or prospect ID. Store source URL or internal file reference, publisher, captured text, SHA-256, optional publication date, capture time, revision number, approval state and indexing state. Unique owner, source reference and content hash. Content is immutable. A corrected source is another revision. |
| PortfolioChunk | Revision ID, ordinal, section path, start and end offsets, content hash, domain, use cases, region, tech stack and chunker version. Unique revision, chunker version and ordinal. One Qdrant point per chunk. |
| ProofAtom | Chunk ID, exact source span, approved wording, approved use-case tags, permission `internal / external`, verified by, verified at, optional expiry and revocation. Each represents one proposition. A number and its units must share supporting evidence. |
| ProspectCompany | Display name, canonical host, optional industry and region hints, evidence version, suppression flag and reason. Unique organization and canonical host. Hints never count as evidence. |
| EvidenceSignal | Prospect ID, exactly one source revision ID or interaction ID, type `profile / event / need / route / reply / objection / opt_out / contact`, structured attributes, approved wording, span, review state, review time, reviewer and optional conflict group. Source belongs to this prospect. |
| FitEvaluation | Immutable prospect ID, target ID, evidence and catalog versions, as-of date, rubric version, retrieval config, four factor records, selected matches, total 0–4, gaps, next action, generation status and first expiry. Save the exact referenced atom and signal IDs per factor. Enforce four distinct keys, integer points in {0,1} and total equal to their sum. |
| OutreachDraft | Evaluation ID, optional opportunity ID, purpose `initial / follow_up`, buyer role, tone, revision, previous draft ID, structured parts, question selections, rendered text hash, evidence map and originating run. A follow-up also pins the interaction and opportunity version. |
| DraftApproval | Unique draft revision, rendered hash, reviewer, decision, time and reason. Derive current validity from source versions and latest revision. Preserve invalidated history. |
| CrmOpportunity | Unique prospect ID per organization, owner, stage, next action, due date and associated evaluation ID when qualified. Active stages require owner, action and date. No forecast value in v1. |
| Interaction | Opportunity ID, channel, direction, event time, verified operator note, optional related approved draft ID and correction pointer. Preserve reported statements as attributed statements. Never treat a sent note as a reply. |
| StageChange | Append-only opportunity ID, from/to stage, expected version, actor, reason and supporting review, draft or interaction IDs as required by [CRM rules](PRD.md#crm-rules). Unique opportunity and resulting version. |
| TaskRun, RunEvidence | Run stores task, account, optional evaluation and draft IDs, configuration versions, request ID, context digest, status, timings, token counts and validated output. Manifest rows reference exactly one signal or proof, content hash, retrieval rank and whether passed to the model. Failed runs may have no evaluation. |
| ReviewEvent, RequestReceipt | Append-only review events capture actor, record, decision, reason and time. Receipts bind organization, actor, route and idempotency key to a request hash and resource ID. Enforce uniqueness before work and commit the result with the mutation. |

**Span convention.** Count Unicode code points in the stored UTF-8 text after normalizing line endings to LF. Start inclusive, end exclusive. Resolve proof spans against the original revision and ensure they lie inside their chunk. For interaction evidence use the stored note. Preserve a checksum of the referenced text.

**Typed signal attributes.** A profile carries industry and market region. An event needs a source publication date and use-case tag to score. A need states the prospect's actual requirement. A route records an official business URL, responsible function and buyer role. Contact and reply signals carry interaction direction and outcome, including `meeting_confirmed`. A deferral objection has a `resume_on` date. If the date is unclear, require clarification before further copy. Opt-out remains effective until explicitly corrected.

**Version boundaries.** Changes to verified profile, event, need or route evidence advance the prospect evidence version. A new interaction advances the opportunity version and invalidates follow-up drafts. It changes fit only if it also changes qualifying evidence. Check suppression independently on every action. A buyer-role change requires a new target revision and route check.

**Integrity and lookup.** Normalize the hostname using lowercase IDNA, drop a trailing dot and one leading `www.`, exclude scheme, port, path and query, and preserve other subdomains. Reject invalid hosts. Concurrent inserts return the existing ID on conflict. Never merge companies by display name. Index scoped signals by prospect, state, type and review time, evaluations by prospect and as-of time, opportunities by stage, owner and due date, interactions by opportunity and event time. Serialize stage changes with the expected version and write their audit event in the same transaction.

### Day 1 storage

Migration `001_accounts` implements the local identity, target, prospect, evaluation and receipt subset. `org_id` is the SQL name for `tenant_or_org_id`. The highest target version is current. A target may have an empty service, role or tags. The initial prospect has evidence version 0. A website identifies the account and never creates a signal. A nonzero evidence version requires a later review workflow and fails closed here.

An evaluation stores its four factors, gaps, retrieval decision, UTC review instant, rubric, matches, total, recommendation and generation state together in `ledger` JSONB. Typed columns pin the source versions and as-of date. The database checks complete factor keys, binary points and the sum, and prevents updates and deletes on targets and evaluations under its row policies. A new review appends another evaluation. The local demo has no model, draft or CRM write path.

### Day 2 storage

Migration `002_evidence` adds forced organization policies and composite foreign keys. The `items` key is the scoped file reference. An immutable `sources` row has one seller item or one prospect, LF-normalized content, SHA-256 digest and revision. A seller revision’s public ID is its source ID. The mutable `editions` row tracks version, review and indexing states. A partial unique index permits one approved revision per item.

`chunks` stores paragraph or table-row offsets. Each `proofs` row references one whole chunk. The approved wording is its original span, with attribution from the item. The case study kind identifies prior work only within that passage. This milestone makes no structured outcome claims. Decisions and supersession are recorded in append-only `review_events`. Proof revocation follows the edition. An expiry instant excludes the proof at equality.

Each public `signals` row refers to its own prospect’s source. The supporting span is the entire captured excerpt, from 0 to its Unicode length. Verification, disputes and revocation advance the account and evidence versions. `searches` holds immutable, unscored matching results with signal, source, chunk and proof IDs, hashes, versions, retrieval configuration, branch ranks and earliest selected expiry. No task prompt or generated copy exists. Reads hide historical matches. A failed retrieval records `prospects.search_failed_at` without adding a score or replacing the previous review.

### Day 3 storage

The existing `evaluations` table and its forced row policies, immutable ledger and sum constraint support this milestone without a migration. New reviews use the stored UTC as-of date, target ID, prospect evidence version, catalog version and earliest exclusive expiry. Each ledger stores the rubric, ordered M/T/P/R factors, binary points, typed references, gap codes, reasons, next action, current profile labels, newest eligible event date, conflict flag and search configuration. The API recomputes the sum and checks that the first supporting pair matches P. An old website-only ledger with empty refs remains readable.

The JSONB `manifest` maps each typed ref to the factor keys it supports, source ID, SHA-256, version, exact offsets and expiry. A signal uses its decision version and a proof uses the immutable seller revision number. Candidate pairs retain the chunk ID and both ranks. The `tasks` array records task order, status, local envelope digest, included IDs, budget components, pruned count, invocation flag and any validated replay selections. Included IDs describe assembly. Only an invoked run passed them to a test callable. Raw envelopes are never stored. These embedded records implement the local manifest subset of the proposed TaskRun and RunEvidence relations.

The two Day 3 output contracts use a strict discriminated success or refusal, schema version `v1`, canonical typed UUID refs and bounded selections. The matching templates are `need_match` and `event_hypothesis`. A linked case must be a distinct retrieved case for the same seller, signal and tag. Qualification may order factors and select a missing key for investigation. Neither result accepts prose, arithmetic, links or mutations.

### Day 4 storage

Migration `003_outreach` adds two append-only tables with forced organization policies. A draft pins the prospect and evaluation by composite foreign key. The previous draft ID and increasing per-prospect revision form a history across evaluations. The current head is the greatest revision. The immutable JSONB snapshot contains role, tone, selections, rendered subject, body, three questions, slot-to-ref map, included citations and task metadata. SHA-256 covers canonical JSON of all rendered fields including the map. The server stores no raw prompt.

An approval records the operator, time, decision and confirmation reason. A unique constraint allows one decision per draft. A composite foreign key binds the subject, revision ID and rendered hash. Only a current revision with eligible evidence and a current evaluation can display approved status. An earlier decision retains its timestamp when historical. The read projection removes copy, selections, task details and citations on invalidation.

`OutreachV1` accepts the shared success/refusal structure. Success selects role, tone, subject (`update` or `question`), opening signal, primary proof, nullable case proof, request (`discuss` or `compare`) and a permutation of three distinct intents. Each question references the selected event. Refusals require nonempty gaps and omit the result. Validate every ID against the included evidence, including the optional case after pruning. The local editor allows a tone switch only. The model contract accepts no approval, email prose or address.

### Day 5 storage

Migration `004_crm` extends the existing tables without changing earlier migrations. See the [implemented relationships](day-5-walkthrough.md#how-one-action-becomes-a-durable-record). All three new relations have forced organization policies and composite subject keys.

- `opportunities` stores one task per prospect, stage, qualified evaluation, actor, dates and version starting at 1. Owner is a work assignment label. The authenticated actor comes from the session. The pipeline indexes support stage, owner and due date.
- `interactions` stores confirmed observations directly as structured evidence. These records are the local equivalent of interaction signals. They never enter public scoring signals. Only the verified form is accepted. The event and recording times are distinct. The outcome is one of contact, reply, agreed, meeting_confirmed, receipt, objection, follow_up_requested, deferred, opt_out, conflict or note. The contact references a same-prospect approval. Corrections require a reason and a unique predecessor in the same opportunity. An opt-out event is the suppression audit record. The transaction updates the existing prospect flag and reason without changing evidence_version.
- `stage_changes` records creation from version 0 and each confirmed edge with expected and resulting versions. A unique resulting version and immutable policies protect history. Task edits and interactions also advance the head, so stage versions may skip numbers. The latest task edit is attributed on the head and in its scoped receipt.
- `drafts` retains one increasing revision sequence per prospect. Find the latest revision separately per purpose. All existing rows default to initial. A follow-up pins the opportunity, its version and latest effective interaction. A new interaction, task edit or transition invalidates that draft. The snapshot stores the typed follow-up choice, included event IDs, evidence manifest, task digest, rendered copy and hash. Existing approvals retain their immutable decision records. Downgrade refuses to discard populated CRM history.

## Qdrant

Use one physical collection `seller_knowledge_v1` for services and cases. Its two evidence types share a vector space. Keep prospect and CRM text out of it. Point ID equals the PostgreSQL chunk UUID. Store section text as `page_content` and fields below under `metadata`. Use actual filter paths such as `metadata.tenant_or_org_id`.

- Named vector `dense` uses local [BGE small English v1.5](https://huggingface.co/BAAI/bge-small-en-v1.5), 384 dimensions, cosine distance. Named sparse vector `sparse` uses [Qdrant BM25 via FastEmbed](https://docs.langchain.com/oss/python/integrations/vectorstores/qdrant) with IDF applied once. Pin model artifacts and tokenizer at setup.
- Search both branches with identical restrictions and fuse by [reciprocal rank fusion](https://qdrant.tech/documentation/search/hybrid-queries/). Maintain keyword and datetime payload indexes for the [filter fields](https://qdrant.tech/documentation/search/filtering/).

| Metadata | Type and meaning |
| --- | --- |
| `tenant_or_org_id`, `item_id`, `revision_id`, `chunk_id` | UUID keywords. Organization and allowlisted current revisions are mandatory. |
| `domain`, `tech_stack`, `region`, `use_cases` | Keyword arrays. Domain is business sector, e.g. retail. Region is served market, e.g. GB or global. Use normalized taxonomy values. Empty tech list means unknown. |
| `evidence_type` | Keyword `service / case_study`. Never infer a past delivery from a service page. |
| `recency`, `expires_at` | RFC 3339 UTC datetimes for seller approval and optional expiry. Recency is independent of the prospect event date. |
| `status`, `permission`, `content_hash`, `embedding_version` | Keywords for retrieval eligibility and cross-checks. Only index external-approved chunks, separating mixed-permission passages first. |

Revision review states are `pending / approved / revoked / superseded`. Seller indexing states are `pending / ready / failed`. Signal states are `pending / verified / disputed / revoked`. Fail closed on missing metadata, mismatched owner, superseded revision, inconsistent hash or invalid span.

## Strict Pydantic output contracts

Use [Pydantic strict validation](https://pydantic.dev/docs/validation/latest/concepts/strict_mode/) at every boundary, forbid extra fields recursively and use discriminated variants. Require all keys for a variant. Validate UUID and ISO date strings as canonical JSON values. Reject coercions, unknown enum values, duplicate IDs, unbounded text and partial outputs. Provider-side [structured output](https://docs.langchain.com/oss/python/langchain/structured-output) supplements the server checks.

**Shared vocabulary**

- `Ref` is a typed pair of `kind = signal | proof` and `id`. Resolve against the task manifest, then recheck the source. The API supplies the URL, excerpt, offsets and date. The model cannot supply links.
- `Fact` selects one approved statement by ref. `Hypothesis` selects a conditional scenario template and at least one relevant ref. Neither can introduce free-form assertions. `Gap` contains a field, reason code and optional conflicting refs. Reasons include missing, stale, disputed, suppressed, incompatible and unverified.
- A successful task returns `task`, `schema_version`, `status=ok`, typed `result` and `gaps`. A refusal uses `status=insufficient_evidence | blocked`, at least one gap and no result. Provider outages are operational errors, never evidence refusals.

| Task contract | Model selects | FastAPI validates or derives |
| --- | --- | --- |
| `SolutionMatchV1` | One to three distinct pairs of prospect signal ref and seller proof ref, shared use-case key, relation `stated_need / possible_application`, rationale template and optional case proof ref. | Confirm overlap, source type, ownership and permission. A claimed result requires case proof. A missing case remains a visible gap. |
| `QualificationV1` | Ordered factor keys, fact refs from each supported factor and a next research question intent for a missing factor, nullable when complete. | Confirm M/T/P/R each appear exactly once with the ledger's refs. Server assembles `Factor(key, weight, points, refs, reason)`, total, gaps and disposition. No model score field. |
| `OutreachV1` | Subject template, approved opening fact, seller proof, optional case proof, role, tone, call-to-action template and exactly three distinct question intents with supporting refs. | Check requested role and tone, current review, approved slots, length and no unsupported premises. Render preview or reviewable email with clause-to-ref map. |
| `FollowUpV1` | Latest verified interaction ref, objection refs, response template, supporting proof refs, next-action intent and proposed stage or null. | Validate interaction order, suppression and allowed stage evidence. Render a draft and suggestion only. The mutation endpoint validates them again independently. |

Task templates are versioned, reviewed English phrases with typed slots. Reject unknown template IDs or unbound slots. Store the exact rendered revision, claim map and source manifest so the reviewer can reproduce what was approved.

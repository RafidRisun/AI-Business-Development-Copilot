# AI Business Development Copilot Implementation Plan

> **Execution** — Work through the milestone the user requests. Keep later milestones open. Record verification results and explain the relevant concepts as you work.

**Goal** — In 5–7 focused days, help a representative research ten prospects, justify a shortlist, review grounded messages and manage next actions.

**Architecture** — Deliver one browser-to-database review first. Add real retrieval, model-assisted decisions and the CRM to that same path. Keep ledger calculations and writes inside FastAPI.

**Tech stack** — Next.js App Router with TypeScript, FastAPI and Python, LangChain, Qdrant, strict Pydantic and PostgreSQL.

**Spec** — Read the [PRD](PRD.md), [architecture](architecture.md), [data model](data-model.md), [context blueprints](context-engineering.md) and [evaluation gates](testing-and-evals.md) together. [AGENTS](../AGENTS.md) defines the planned shell commands.

## Session handoff

**Discover · 23 December 2026.** The Day 7 work reached `origin/main` in `3841f7e`. The new local search lives on `codex/discover`. Fetch and verify its remote tip before continuing. See the [operator guide](../README.md#discover-work), [source limits](architecture.md#discover) and [verification](testing-and-evals.md#discover).

- The local app opens Discover. It searches for remote jobs, freelance work and potential clients using the saved profile and approved portfolio. Results vary with live listings. Only a human action saves a website to Prospects. Keep review evidence and contact permissions separate.
- No database migration or change to the public read-only Vercel demo. Development remains at `004_crm`. Preserve the local environment and volumes. D6, D7 and the release gate remain open. No sending, live generation or production rollout.

### Day 7 handoff (historical)

**Day 7 · 17 December 2026.** Continue on `test/day-6-7-evaluations` from verified Day 6 tip `4641fa8`. The dependent Day 5 tip remains `fa52ea8`. Fetch and compare the branch tip with GitHub before further work. See the [recording and review guide](day-7-walkthrough.md) and [verification summary](testing-and-evals.md#test-boundary).

- Baseline 181 tests. Final clean run 185. The new [replay](../evals/results/day7-replay.json) matches Day 6 except timings. Dense recall failed again on R01 and R02. Hybrid passed with one missed R01 passage. Preserve the frozen labels and failed result. Collect independent queries before tuning.
- The [ten-account sample](../apps/web/tests/portfolio/sample.json) was frozen at `7dfd9c8`. Keep the independent reviewer away from the film and answer key until after the manual pass. [Paired study](../evals/paired-review.html) and [clause review](../evals/clause-review.html) are local worksheets. No human responses have been recorded.
- Development remains at `004_crm` with existing credentials and volumes. Test services removed. No real intake, live repetitions, sending or merge. D6 and D7 remain open. The release gate remains open.

### Day 6 handoff (historical)

**Day 6 · 17 December 2026.** Branch `test/day-6-7-evaluations` depends on the verified unmerged Day 5 tip `fa52ea8ddb59e455aef13324d702a2de43217ba6`. At creation GitHub main was `66b4d03`. Compare against Day 5 until merged. Fetch origin and verify the evaluation tip before continuing on this same branch.

- Labels and recordings frozen at `f19bfbf`, N04 draft fix at `b622a62`, offline runner and tests at `56dc555`. The [walkthrough](day-6-walkthrough.md) explains the [report](../evals/results/day6-replay.json). No change to G01–G06, production retrieval, database schema or development data. The private test stack was removed after verification.
- Reproduced 168 baseline tests and passed 181 after implementation. All 15 decision checks passed. Hybrid met the retrieval thresholds. Dense recall was 16/18, below 90%, so replay exits 1. Keep this failure visible. Inspect both [ranking probes](testing-and-evals.md#test-boundary) before any future changes. Use new held-out queries for a wider estimate.
- D6 and D7 remain open. No real intake, provider calls, delivery or Day 7 demonstration. Human clause review is pending. Use a separate sample for the later portfolio comparison. Keep blocked gates separate from measured outcomes.

### Day 5 handoff (historical)

**Day 5 · 17 December 2026.** Branch `feat/day-5-crm` starts at verified unmerged Day 4 commit `518aa69aea9f42fe9af63fb9ce2760bb123c57db`. At branch creation `origin/main` remained at `66b4d03`. Compare with Day 4 until that dependency merges. Fetch and compare the remote Day 5 tip before starting another branch.

- API and migration `93c415d`, web and Chromium `fb26953`. Read [the walkthrough](day-5-walkthrough.md) and [measured checks](testing-and-evals.md#test-boundary). Development reached `004_crm` with the same target and ignored environment. Preserve its volumes. The private stack was stopped after verification.
- Only synthetic exercises and reviewed local composition were used. D6 and D7 remain unresolved. No real seller intake, sending, live chat, replay runner, benchmark or final portfolio demonstration. G10 is an isolated CRM test variant. Its benchmark label is still pending.
- Next milestone starts with frozen G07–G10 labels and negative variants before tuning. Keep the existing G01–G06 file stable. Decide sample and metrics before comparing retrieval approaches. Keep live checks blocked unless separately authorized and configured.

### Archived Day 6 prompt

> Start Day 6 only. Read AGENTS.md, the session handoff, project contracts and Day 3–5 walkthroughs. Inspect Git status, fetch origin, verify the Day 5 tip and follow the dependent branch policy for test/day-6-7-evaluations. Preserve credentials, .env and volumes. Reproduce the 168-test baseline in bdtest. Teach as we build and explain Docker commands before running them. Freeze synthetic G07–G10 labels and negative cases first. Use failure-first tests to build isolated replay and compare dense and hybrid retrieval against the same labels. Report measured results and blocked gates separately. Keep D6 and D7 closed to real intake and live generation. Never send or merge. Verify, document, commit, push and compare hashes. Stop before the Day 7 portfolio demonstration.

### Day 4 handoff (historical)

**Day 4 · 16 December 2026.** Branch `feat/day-4-outreach` depends on verified unmerged Day 3 tip `1088c3dbd59dc5ea56c91ebbae81cb450683766b`. At branch creation `origin/main` was `66b4d03`. Review the diff against Day 3 until the dependency merges. Fetch and verify the Day 4 remote tip before branching again.

- The [outreach walkthrough](day-4-walkthrough.md) follows G02 through the strict contract, source checks and human review. See the [measured checks](testing-and-evals.md#test-boundary). Development is at `003_outreach` with its original target ID, ignored environment and named volumes. The local index is ready. The browser exercise runs only on the private test stack.
- D6 and D7 remain open. Keep real seller intake and live inference off. Template composition is local. Provider selection, rates, spending cap, privacy terms, tokenizer, request boundaries, retries and timeouts still need resolution before any live generation.
- Stop at approval. A later Day 5 implementation must recheck draft validity from the latest evaluation, revision and evidence. Approval alone proves no contact. Do not infer a stage or create an opportunity from a draft.

### Copyable prompt for Day 5

> Start Day 5 only. Read AGENTS.md, the session handoff, project docs and walkthroughs. Fetch origin, inspect status and verify ancestry. Follow the dependent branch rule for feat/day-5-crm. Preserve the environment, credentials and volumes. Reproduce the Day 4 baseline. Teach as we build. Test stale versions, duplicate creation, invalid stage changes, opt-outs and CSV formula handling before implementation. Use isolated synthetic data only. Keep real intake and live generation disabled unless separately approved. Never send. Verify, document, commit, push and compare hashes. Stop before Days 6–7.

### Day 3 handoff (historical)

**Day 3 · 16 December 2026.** Branch `feat/day-3-fit-review` starts at verified unmerged Day 2 tip `6f4533692e7f270ceab14e5263eab746a4275a3b`. At branch creation `origin/main` was `66b4d03`. Review this branch against Day 2 until its prerequisite merges. Fetch and compare the Day 3 remote tip before branching for Day 4.

- Frozen labels at `0cdb878`. API and isolated verification at `b791231`, web at `9344d29`. See [Day 3 checks](testing-and-evals.md#test-boundary) and [the walkthrough](day-3-walkthrough.md). Keep the ignored local environment and named volumes. No migration beyond `002_evidence` is required.
- Keep D6 and D7 open. Only local retrieval and deterministic decisions are enabled. Test injections run synchronously in the existing transaction. Future live inference needs approved cost, privacy and tokenizer settings, separate request boundaries, timeouts and retries. No live or full benchmark claims.
- Next, start Day 4 only on explicit request. Test missing route, missing proof, stale evidence, conflicts, unrelated citations and edited text before building any draft or approval path. Never send.

### Archived Day 4 prompt

> Start Day 4 only. Read AGENTS.md, the session handoff, project docs and prior research. Verify origin, Git ancestry, Docker and the Day 3 baseline. Follow the dependency rule for feat/day-4-outreach. Teach as we build. Write failing grounding and approval tests first. Implement only the reviewed outreach preview, three discovery questions and human approval gates in the Day 4 plan. Keep real intake and live generation disabled pending separate explicit approval. Use isolated fixtures only. Verify, document, commit, push and compare hashes. Do not send, merge or implement CRM.

### Previous handoff (historical)

**Day 2 · 16 December 2026.** Branch `feat/day-2-evidence-retrieval` depends on the verified Day 1 tip `843c9789f9a3d64730a5981f662b7fe4ebc5ed8d`. At branch creation GitHub main was still at `66b4d03`. Review the Day 2 diff against Day 1 until that prerequisite merges. Fetch origin and inspect status and branch ancestry before the next milestone.

- WSL 2 running with Docker Desktop, Linux Engine 29.10.2 and Compose v5.8.1. If PowerShell lacks Docker on PATH, use `$env:LOCALAPPDATA\Programs\DockerDesktop\resources\bin\docker.exe`.
- Implementation `a09223c` passed 45 tests. All four development services were healthy at handoff and the isolated stack was stopped. Preserve the ignored `.env` and development volumes. Follow [setup](../README.md#run-locally) through `app.index ensure`. The API image includes local model files. See [measured checks](testing-and-evals.md#test-boundary).
- Real seller material and live generation remain unapproved. Resolve D6 before real intake and D7 before live inference. Keep synthetic fixtures in the isolated stack. Recheck ESLint compatibility before any upgrade.
- When requested, start Day 3 with G01–G06 labels and failing ledger tests. Evidence-backed reviews currently return unscored candidates. The website-only path retains the Day 1 negative ledger.

### Archived Day 3 prompt

> Start Day 3 only. Read AGENTS.md, docs/*.md and the earlier research. Verify Git, Docker and the Day 2 baseline. Follow the dependency rule below for feat/day-3-fit-review. Teach as we build. Freeze labels before tuning. Keep live generation disabled unless explicitly approved. Verify, document, commit, push, compare hashes and stop before Day 4.

## Learning through the build

Act as a hands-on mentor. When a concept first becomes relevant, explain the problem it solves in plain English, show one input and expected output from this project, then connect the actual result to the code or command. Explain new Docker commands before running them. Offer a short exercise or interview question at the end of each milestone. Continue without requiring a quiz response.

| Milestone | Teach while building | Demonstrate |
| --- | --- | --- |
| Day 1 | Docker images, containers, Compose services, internal DNS, ports, health checks and volumes | Trace a form submission through Next.js and FastAPI to PostgreSQL. Explain why an empty `docker ps` can be healthy. Verify persistence through a reload and a service restart without deleting volumes. |
| Day 2 | LangChain documents and retrievers, embeddings, Qdrant collections, points, metadata filters and hybrid search | Follow one approved service paragraph into Qdrant. Inspect its returned ID and rank. Show why the same query under another organization cannot retrieve it. |
| Day 3 | Retrieval-augmented generation and context engineering, including what belongs in the prompt, budgeting and citation checks | Trace a query through retrieval, filtered evidence, LangChain and Pydantic. Remove one source and show how the evidence and score change independently of model phrasing. |
| Day 4 | Task-specific context, untrusted text, structured output and human approval | Compare qualification and outreach inputs for the same prospect. Reject a plausible claim with an unrelated citation. |
| Day 5 | Verified interaction history and the boundary between model suggestions and CRM actions | Show why an opt-out blocks follow-up even with a 4/4 fit score. |
| Days 6–7 | Retrieval precision, recall, grounding, abstention and reproducible evaluations | Compare dense and hybrid results on the same labeled queries and explain one missed match. |

## Git and GitHub

The requested origin is [RafidRisun/AI-Business-Development-Copilot](https://github.com/RafidRisun/AI-Business-Development-Copilot). Keep `main` as the stable baseline. The initial documentation commit establishes the repository. Subsequent work goes to topic branches.

1. Resume the existing working branch if it contains the milestone. Day 1 uses `feat/day-1-prospect-review`. Do not recreate it or discard unrelated local work.
2. For later milestones, branch from updated `main` once prerequisites have merged. Use `feat/day-2-evidence-retrieval`, `feat/day-3-fit-review`, `feat/day-4-outreach`, `feat/day-5-crm` and `test/day-6-7-evaluations`. If a prerequisite is still under review, branch from its verified tip and document the dependency.
3. Stage only relevant files. Check `git diff --cached --check` and inspect the staged changes. Exclude real credentials, private source data, local volumes, generated dependencies and unredacted logs. Commit coherent tested changes with descriptive messages.
4. Push completed work with `git push -u origin HEAD` on the named topic branch. Compare `git rev-parse HEAD` to the commit returned by `git ls-remote origin "refs/heads/$(git branch --show-current)"`. Report any mismatch. Use a pull request for integration. Leave merging and branch deletion to a separate explicit request.

## Global constraints

- Use organization-scoped reads, verified evidence, immutable source versions and English output. Never substitute fixtures in a real workflow.
- Keep every factual clause traceable. Scores use the four one-point factors in PRD v1. Every approval and stage change is a separate human action.
- Limit scope to the local single-operator demo. No crawling, sending, production deployment or live CRM integration.
- Estimate assumes one experienced developer, an available container runtime, an approved chat provider and prepared source material. Five days covers the core path if these are ready. Reserve days 6–7 for hardening and measurement. Keep release gates even if the schedule slips.

## Review focus

1. A pasted URL with no verified text must create no support for a claim.
2. A superseded source must be unusable even while its old vector is searchable.
3. A recently captured old announcement must retain its original age.
4. Editing a supported sentence must invalidate the previous approval.
5. Duplicate imports and concurrent stage changes must preserve one opportunity and one transition per version.

## Decisions and open questions

Recorded **16 December 2026**. Resolve the open items before their dependent milestone. The defaults below keep unrelated work moving.

| ID | Status | Decision, assumption or question | Effect |
| --- | --- | --- | --- |
| D1 | Fixed | The requested stack supersedes the earlier SQLite suggestion. | PostgreSQL owns structured and audit data. Qdrant holds derived seller vectors only. |
| D2 | Proposed | Start with UK retail, e-commerce testing, one seller, ten companies and the existing four-point rubric. | A 3/4 lacking only a buyer route can generate an internal preview. Only 4/4 can be approved. |
| D3 | Proposed | Public source intake is manual, dated and verified. Use a 90-day window and explicit conflict handling. | No promise of live web freshness. Users see publication, capture, review and expiry separately. |
| D4 | Implemented | One prospect per normalized host, one opportunity per prospect. | Distinct subsidiaries sharing a host need operator review. Do not auto-merge across hosts. |
| D5 | Stack verified | Docker Desktop uses WSL 2 and the Linux engine. Compose v5.8.1 was available on 16 December 2026. | All four Day 1 health checks passed. |
| D6 | Open before real intake | Which company owns the seller portfolio, what evidence is externally usable, and who can approve it? | Use clearly marked synthetic fixtures for tests. Public third-party examples confer no seller permission. |
| D7 | Open before live inference | Which chat model, endpoint, tokenizer, data policy and spending limit are approved? | Require structured outputs, an 8,192-token window and permitted data handling. Disable real generation until configured. Local embeddings are proposed. |
| D8 | Open before shared access | Will anyone beyond the local operator use the service? | Shared deployment requires an identity provider, role review, retention rules and a deployment security review. |
| D9 | Day 1 implemented | Generate local credentials once. Create empty target version 0 and accept partial profiles. Save only normalized hosts. | A target edit creates a new revision and flags older reviews as historical. An unverified host always leaves four evidence gaps. |
| D10 | Day 2 implemented | Scope seller files to the authenticated organization and filename. The seller label cannot set scope. Select whole paragraphs or table rows with their headings. Require the exact canonical prospect host for verification. | Other hosts stay unverified. Split mixed permissions before approval. Replacement and revocation invalidate earlier proof even while old points remain. |
| D11 | Day 2 implemented | Use pinned local FastEmbed models, both Qdrant branches and LangChain rank fusion. Persist unscored searches separately from fit evaluations. | Present source pairs without AI prose. A broken index returns 503. Day 3 supersedes this write path. |
| D12 | Day 3 implemented | Keep the top three current, undisputed accounts scoring 2 or more. Apply filters first. Keep park recommendations visible separately. | A shortlist may have fewer than three accounts. Only a fresh verified profile supplies market and industry filters. |
| D13 | Day 3 implemented | Use the existing evaluation JSONB ledger and embedded task records. Restrict response injection to isolated tests. Measure local envelope bytes until D7. | No new migration or live inference. Preserve the generated API schema and real index failure behavior. |
| D14 | Day 4 implemented | Use explicit reviewed templates, one target role and two tones. Require a retrieved pair for the selected trigger. Use a topic phrase only from a reviewed vocabulary and the matching passage. | No free-form edits, silent replay, inferred failures or outbound action. Missing R alone permits an internal preview. A separate need cannot justify a trigger-specific opening. |
| D15 | Day 4 implemented | Persist immutable draft revisions and one confirmed approval per revision. Bind the rendered hash, reviewer and current evaluation under a prospect lock. | Direct API calls recheck current evidence and versions. A new revision, new evaluation or lost eligibility invalidates the old decision without erasing it. |
| D16 | Day 5 implemented | Serialize CRM and draft decisions under one prospect lock. Require an explicit actor confirmation and a reason per stage. Maintain independent current heads for initial and follow-up copy. | A new follow-up cannot replace the initial approval that supported actual contact. A changed opportunity version invalidates that follow-up. |
| D17 | Day 5 implemented | Use verified structured outcomes, append-only corrections and exact event order. Pause reminders for suppression, deferral, CRM conflicts and parking. Keep suppression separate from fit. | A buyer can be a 4/4 and still be ineligible. Resume dates are inclusive in Dhaka. Renewal of agreement is required after a later objection or deferral. |
| D18 | Day 6 implemented | Compare paired top-five lists on a frozen synthetic sample in a private CLI process. Retain hybrid and fail replay when either mode misses a measured gate. | A passing test suite can correctly report a failed dense benchmark. Human and live checks remain separate. |
| D19 | Day 6 implemented | A verified incompatible profile may supply filter metadata with no M support. Preserve identity, freshness and permission checks. | N04 returns a missing-evidence refusal. Revocation still makes the review stale. |
| D20 | Day 7 offline replay | Discard synchronous test responses returned at or beyond 15 seconds. Keep late and invalid responses distinct from business refusals. | An unavailable task supplies no selection. A live transport still needs cancellation, a whole-review deadline and retry limits before D7 can close. |
| D21 | Day 7 protocol | Freeze a [separate portfolio](../apps/web/tests/portfolio/sample.json) before observing scores. Time HTTP reviews separately from operator decisions. | Expected ranks test the sort. Only a reviewer can supply independent preferences, human timings and factual corrections. |
| D22 | Day 7 wording | Render the reviewed phrase “stock updates” without a second “update” in the subject. Preserve the selected event reference. | The exact text hash still gates approval. Refresh an affected old unapproved draft before approval. |
| D23 | Portfolio hosting | The repository root builds the read-only Day 7 portfolio for Vercel. | Publish only the synthetic snapshot and recording. The operator application stays local. D6, D7 and D8 remain open. |
| D24 | Discover | Search public job, project, directory and tender feeds on opening the local page. Use approved portfolio wording and profile preferences locally. | The requested automatic search extends manual research. Source links and shared terms are suggestions only. No crawling, profile text transmission, automatic import, delivery or change to the review rubric. |

## Work map and verification

Paths below are planned relative to the workspace. API paths use `apps/api/app/`, API tests use `apps/api/tests/`, web routes use `apps/web/src/app/`. The root commands use lockfiles and isolated services. For each milestone, run the named test before implementing its behavior, confirm the intended failure, then repeat after the change. Record passing evidence or a blocker beside the checkbox.

### Day 1 · A prospect with no evidence, end to end

**Files** — Root Compose manifests and environment example, API and web Dockerfiles and lockfiles, `main.py`, `core/`, `prospects/`, `reviews/`, `apps/api/migrations/`, `prospects/page.tsx`, `apps/web/src/lib/api.ts`.

- [x] Define environment validation and isolate the test stack. Start DB, Qdrant, API and web with readiness checks. Missing provider configuration must visibly disable generation.
- [x] Add a failing `integration/test_api.py` case for an empty profile and an unverified URL. Add a browser test in `apps/web/tests/e2e/research.spec.ts` that reloads the account.
- [x] Implement scoped target, prospect and review records with `PUT /v1/target`, `POST /v1/prospects` and `POST /v1/prospects/{id}/reviews`. Return an actual empty-evidence ledger. Do not invent a successful match.
- [x] Connect the Next.js list and detail to the API. Verify after refresh that the host persists, all four gaps are visible, the score is 0/4, and no model call or draft exists.

**Verified 16 December 2026** — Initial 404 failures reproduced. All four services healthy, migration at head, G05 website-only variant confirmed after reload and API/web restart. [Measured checks](testing-and-evals.md#test-boundary).

**Gate** — FR2 and FR4 have a working negative path from the browser through FastAPI to PostgreSQL. Setup through migrations and the first browser test pass.

### Day 2 · Evidence, indexing and one real match

**Files** — `portfolio/`, `prospects/signals.py`, `index.py`, `ai/retrieval.py`, `portfolio/page.tsx`, `prospects/[id]/page.tsx`.

- [x] Add `integration/test_retrieval.py` cases for duplicate uploads, stale points, unrelated organizations and failed indexing. Verify the tests catch unsafe retrieval.
- [x] Build immutable source intake, span review, permission decisions and revocation. Expose approval and retry states in the UI. Implement the root `app.index ensure` command.
- [x] Index one approved service and case using local dense and sparse vectors. Query through LangChain and return eligible signal/proof pairs with resolvable excerpts.
- [x] Verify a correct match, replace the source while leaving its point present, and confirm the old proof disappears. Repeat with the vector store offline and confirm the review reports an operational failure.

**Verified 16 December 2026** — 38 Python, 3 Vitest and 4 Chromium tests passed. The isolated outage walkthrough also confirmed failure and recovery. Development migrated to `002_evidence` with the target ID preserved. [Measured checks](testing-and-evals.md#test-boundary).

**Gate** — FR1–FR3 support one real retrieval path. The same input in another organization produces no leaked IDs or text.

### Day 3 · Explainable review and shortlist

**Files** — `reviews/fit.py`, `ai/contracts.py`, `ai/context.py`, `ai/matching.py`, `ai/qualification.py`, prospect detail and list views.

- [x] Freeze G01–G06 labels before tuning. Add `unit/test_fit.py`, `unit/test_eligibility.py`, `unit/test_context.py` and `unit/test_contracts.py`. Include a newly captured 91-day-old event.
- [x] Implement the rule ledger and manifest. Run `SolutionMatchV1` before `QualificationV1`. Bind every displayed factor to its approved evidence or explicit gap.
- [x] Add filtered ranking, recency labels and citation inspection. Recheck versions before saving. Verify changing a provider response cannot alter the total.
- [x] Reproduce G01 at 3/4, G02 at 4/4 and G05 at 0/4. Verify stable order and exact 90-day inclusion. Distinguish unavailable AI explanation from missing seller proof.

**Verified 16 December 2026** — 86 Python, 5 Vitest and 5 Chromium checks passed. Exact G01–G06 vectors and authorized chunk IDs matched the frozen labels. A G01 test replay reversed explanation order with no score change. Proof withdrawal dropped 3/4 to 2/4. [Results](testing-and-evals.md#test-boundary).

**Gate** — FR3–FR4 pass the factor, isolation and freshness tests. A reviewer can explain every awarded and withheld point.

### Day 4 · Outreach and discovery

**Files** — `drafts/`, `ai/outreach.py`, `ai/grounding.py`, `prospects/[id]/DraftPanel.tsx`, `apps/web/tests/unit/DraftPanel.test.tsx`.

- [x] Add `unit/test_grounding.py` and UI tests for a plausible wrong citation, an embedded instruction, a changed sentence and an expired approval.
- [x] Implement `OutreachV1`, reviewed templates, exactly three question intents, the evidence panel and server-side draft revision checks.
- [x] Verify G01 cannot be approved, G02 can be approved and editing G02 removes approval. Verify G06 yields gaps without copy. Repeat rejected actions directly against the API.

**Verified 16 December 2026** — API `3f8f2d1`, wording `a743477` and web `19c24e4`. The clean suite passed 102 Python, 8 Vitest and 6 Chromium tests, 116 total. See [results and limitations](testing-and-evals.md#test-boundary).

**Gate** — FR5 passes. Every factual clause resolves to the correct supporting span. There is no outbound delivery action.

### Day 5 · Pipeline and follow-up

**Files** — `crm/`, `ai/follow_up.py`, `pipeline/page.tsx`, `apps/web/tests/e2e/pipeline.spec.ts`.

- [x] Add `unit/test_crm.py` and `integration/test_crm.py` for concurrent creation, stale versions, stage guards, opt-outs, duplicate requests and CSV formula handling.
- [x] Implement transactional opportunities, verified interactions, stage history and filtered CSV. Add owner, due date, stage counts and next actions to the dashboard.
- [x] Implement `FollowUpV1` with objection and deferral handling. Check that suggestions alone leave persisted stages unchanged.
- [x] Walk G02 through research, qualification, recorded contact and confirmed discovery. Race two updates and verify a single resulting audit event. Confirm G10 blocks follow-ups.

**Verified 17 December 2026** — 150 Python, 10 Vitest and 8 Chromium tests passed on a fresh private stack. See [verification](testing-and-evals.md#test-boundary) for scope and limitations.

**Gate** — FR6 passes. All six journeys are connected and the dashboard matches the exported rows.

### Days 6–7 · Evaluation, fixes and demonstration

**Files** — `evals/scenarios/`, `app.evals` at `apps/api/app/evals.py`, `evals/results/`, test manifest and the existing documentation.

- [x] Complete G07–G10 and negative variants. Run dense and hybrid evaluations on the same labels. Inspect scope filters and each missed positive before changing the retrieval defaults.
- [x] Verify the offline CLI, all four replay contracts, scope checks, missing recordings and redacted results. Repeat rankings after a clean rebuild. [Day 6 results](testing-and-evals.md#test-boundary) cover 163 Python, 10 Vitest and 8 Chromium tests. No retrieval defaults changed.
- [x] Exercise slow test callables, invalid output, empty retrieval, stale approvals and concurrent writes. Verify the [root commands](../AGENTS.md) including clean setup. See [Day 7 checks](testing-and-evals.md#test-boundary). Actual provider behavior remains untested.
- [ ] Run three live repetitions when approved. Report replay and live outcomes separately, including blocked checks. Require every [release gate](testing-and-evals.md#metrics-and-gates) before claiming success.
- [x] Record the [90-second walkthrough](../evals/results/day7.webm) covering a 3/4 preview, simulated approval on 4/4, a parked account, a historical score and filtered CSV. Show measured results and exclusions.
- [ ] Complete the paired ten-account human comparison and the separate replay clause audit. Automated browser runs are excluded.

**Gate** — Attach the test summary, redacted metrics and limitations to the implementation review. If a gate fails, record the exact case and leave the milestone open.

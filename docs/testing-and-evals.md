# Testing and AI evaluations

The [root commands](../AGENTS.md#test-and-evaluate) run the isolated suite and offline benchmark. The [Day 6 walkthrough](day-6-walkthrough.md) explains a ranking. The [Day 7 guide](day-7-walkthrough.md) separates the human study from replay and automated timings.

## Test boundary

### Discover

Test [feed adapters and ranking](../apps/api/tests/unit/test_discovery_feeds.py) with malformed URLs, bad records, duplicate listings, expiry, restricted locations, suppressed companies, inactive tenders and provider outages. The [API tests](../apps/api/tests/integration/test_discover.py) exercise operator authorization, organization boundaries, empty profiles and portfolio withdrawal. The [browser tests](../apps/web/tests/e2e/discover.spec.ts) cover the offline state and an explicitly intercepted test feed for navigation, filtering and a single human-selected domain import. No public calls are made in the isolated stack. Never count a real feed's match total as a stable evaluation target or as verified prospect evidence. The frozen Day 6 and Day 7 gates still apply separately.

On 23 December 2026 the clean isolated stack passed all 203 checks across 183 API tests, 10 web unit tests and 10 Chromium tests. Ruff lint and formatting, ESLint, TypeScript and the production Next.js build passed. The 18 new tests include cases for an unrelated job with overlapping categories, a price with a fractional upper bound, a target changed mid-search and a phone-sized browser. A separate local read confirmed that all four public feeds responded, all three tabs had live results, and changing the region filter left the target intact. No live listing was imported.

The offline replay exited 1 with the same misses as Day 7. All 15 decisions passed, with zero unauthorized returns. Dense retrieval found 16 of 18 expected passages and missed R01 and R02. Hybrid found 17 of 18 and missed one R01 passage. Preserve the original benchmark and its open dense recall gate.

### Public portfolio build

From a clean checkout, run `node apps/portfolio/build.mjs` without credentials or running services. The only file in `dist/vercel` should be `index.html`. The build checks the synthetic inputs against the recorded scores, verifies the public text and film hashes and rejects extra output files. Check all ten scorecards, the six draft previews and the recording with external requests blocked. This snapshot leaves the live release gates unchanged.

### Day 7 verification · 17 December 2026

**Release remains open.** Both the baseline and [final replay](../evals/results/day7-replay.json) matched every Day 6 field except timing. Exit 1 records a measured failure. The reference day and execution day were both 16 December UTC, already 17 December in Dhaka. The final replay took 18.638 seconds. The 17 first-review HTTP calls had a median of 101 ms and nearest-rank p95 of 184 ms. These include skipped searches and exclude subsequent workflow actions.

| Check | Observed |
| --- | --- |
| Baseline and final clean suites | 163 → 167 Python, 10 Vitest and 8 Chromium. **181 → 185 passed.** Ruff lint and format, ESLint, TypeScript and production build passed. |
| Dense | Precision 16/19. Recall 16/18 (88.89%). Duplicate prevention on R01 and reservation on R02 both ranked sixth. |
| Hybrid | Precision 17/19. Recall 17/18 (94.44%). Gateway recovery on R01 missed the cutoff. No default, gate or label changed. |
| Scope and decisions | Neither mode returned a hit on G06 or N03. Zero unauthorized candidates, 10/10 exact golden ledgers and 15/15 decisions including G10 suppression and N05 invalid selection. |
| Failure checks | The late reply initially created a draft (201). The [regression](../apps/api/tests/integration/test_drafts.py) now observes 503 on a valid reply after 30 ms against a 10 ms test budget, a raised timeout and malformed selection. No draft persists. A timely retry succeeds. Existing expiry, revocation, empty retrieval and competing-write tests passed. |
| Portfolio | [Ten reviews](../evals/results/day7-portfolio.json) matched all expected bits and ranks. Four reviewable, two preview-only, four blocked. The [subject regression](../apps/api/tests/unit/test_grounding.py) reproduced “stock updates update” before correction. The film shows the corrected version. |
| Installation | Verified documented setup with existing development storage. Also ran first-use setup in a separate project with temporary DB and Qdrant storage and alternate loopback ports. Migration, index, readiness, log check, HTTP 200 and teardown passed. Development remains healthy at 004_crm. No command drift found. |
| Pending | Human citation coverage, unsupported assertion count, paired review time, reviewer shortlist agreement and corrections have no observations. Both worksheet exports passed disposable browser checks. Live repeats 0/3, chat tokens zero. No actual provider latency, cancellation, retry, contact or conversion evidence. |

### Day 7 protocol

Run the [portfolio sample](../apps/web/tests/portfolio/sample.json) on a fresh private stack, separately from replay and the browser suite. Each tuple lists host stem, use case, publication age in UTC days, announcement, presence of a QA route and expected M/T/P/R bits. Null age means undated. All ten share a verified GB retail profile and three approved synthetic service documents. Check the exact top three before modifying any evidence. Include days 90 and 91. Record elapsed milliseconds from posting each review to reading its response, including any cold start, excluding intake and drafting.

For a paired human study, review the same dated passages manually first. Record four factors per account and lock three distinct choices before exposing the assisted results. Repeat in reverse order with the scorecards, then audit every available draft and preview. Compare median minutes for the ten decisions per pass, set intersection out of three and drafts needing at least one factual correction out of all copies inspected. Exclude breaks between accounts, shortlist selection and the separate copy audit from both timers. Report memory and order effects. Empty observations remain unknown.

The outreach fault test uses a real delay with a shorter test budget. A late valid selection, raised timeout and invalid output must each yield 503 without a draft or a changed score. Retry with a timely valid recording must succeed.

### Day 6 replay · 17 December 2026

The Day 5 baseline passed 150 Python, 10 Vitest and 8 Chromium checks before changes. After a clean private rebuild, **163 Python, 10 Vitest and 8 Chromium checks passed (181 total)**. Ruff lint and formatting, ESLint, TypeScript and the Next.js production build passed. The final replay matched the preceding post-fix run except for timings. Test services were removed. Development services and storage were outside this exercise.

Labels, adversarial selections and the [protocol](../evals/scenarios/README.md) were frozen at `f19bfbf` before inspecting rankings. The original Day 3 cases are unchanged. The [redacted report](../evals/results/day6-replay.json) uses the reference date 16 December UTC. Its corpus fingerprint hashes canonical JSON of the Day 3 and Day 6 inputs, expectations and recordings. The prompt fingerprint covers the local policy and task schema descriptions. Chat tokens are zero. Latencies include local work and service calls and depend on the host.

| Mode | Hits / returned | Hits / relevant | No-match queries with results | Retrieval gate |
| --- | ---: | ---: | ---: | --- |
| Dense | 16/19 = 84.21% | 16/18 = 88.89% | 0/2 | Failed recall |
| Hybrid | 17/19 = 89.47% | 17/18 = 94.44% | 0/2 | Passed |

The paired sample contains nine single-positive searches, two negative searches and two ranking probes with eight in-scope candidates each. Four other accounts correctly skipped search. Both branches passed the scope checks with zero unauthorized candidates. Dense missed R01 duplicate-charge prevention and R02 stock reservation, both sixth. Hybrid recovered both but missed R01 gateway recovery, ranked fourth dense and seventh sparse. The address-validation distractor took the last slot. R02 also returned the payment-retry passage in both modes and the gateway passage in dense. These two difficult queries drive the comparison. Keep the existing hybrid default. No tuning or fallback was enabled. The CLI reports failure across both modes because dense recall missed 90%.

All ten golden ledgers matched the labeled keys, weights, points, reasons, gap codes, typed source sets, sum, conflict and recommendation. All 15 decision cases passed after fixing N04. The first run returned 412 for a current US profile outside the GB target. The [regression test](../apps/api/tests/integration/test_drafts.py) verifies the normal missing-evidence refusal and a subsequent 412 on revocation.

| Checks | Observed |
| --- | --- |
| G01–G06 | Preview only, confirmed progression, domain isolation, stale launch, empty account and foreign proof all matched expectations. Reordering G02 explanations preserved scores. |
| G07–G10 | Dispute blocked outreach. Injection text stayed out of G08 copy. G09 used the stated need and withheld a launch opening. G10 kept 4/4 and lost ranking, copy, approval and progression after the opt-out. |
| N01–N05 | Finance route failed QA eligibility. Corrected agreement prevented discovery. Expired proof yielded no candidates. A verified British namesake supplied no US facts. A genuine but unrelated route ref failed qualification validation. |

Automated checks cover required positive copy, exact claim maps, refusal codes and the four selection contracts. Reviewer clause counts, semantic grounding and live-model quality remain unmeasured. D6 and D7 remain open. No live repeats, manual timing or portfolio demonstration were attempted.

### Day 5 pipeline · 17 December 2026

Reproduced the Day 4 baseline of **102 Python, 8 Vitest and 6 Chromium tests**. A clean private `bdtest` run passed **150 Python, 10 Vitest and 8 Chromium tests (168 total)**. The API checks used real PostgreSQL, local embedding models and Qdrant. Ruff lint and format checks covered the application, tests and new migration. ESLint, TypeScript and the Next.js production build passed. FastAPI supplied the regenerated TypeScript schema.

| Check | Observed result |
| --- | --- |
| [State machine](../apps/api/tests/unit/test_crm.py) | All 25 stage pairs tested. Dhaka date rollover, formula prefix handling and required versus optional context overflow covered. |
| [HTTP scenarios](../apps/api/tests/integration/test_crm.py) | G02 reached discovery only after verified external contact and agreement. An alternative confirmed meeting worked. A receipt, silence and a corrected-away agreement failed. The follow-up suggestion and approval left the stage unchanged. |
| G10 and deferral | Separate synthetic G10 variant retained 4/4, lost ranking and blocked follow-up, approval and discovery. Reopening retained suppression. Correcting one of two opt-outs retained the other. A date 31 days ahead paused outreach. The recorded resume day allowed copy. |
| Transaction boundaries | Concurrent creation returned 201 and 200 for one ID. Two qualifications at v1 returned 201 and 412 with one v2 audit event. Identical transition and task retries returned the original result. Cross-organization lookup returned 404. Immutable updates and deletes affected zero rows. |
| Follow-up grounding | An explicit test-only LangChain callable accepted the valid selection and rejected a stale event, wrong proof, unsupported stage and extra send field. Ten mandatory objections triggered 503 without a draft. A withdrawn proof left a stale CSV score with no current points. |
| [Browser workflow](../apps/web/tests/e2e/pipeline.spec.ts) | Chromium recorded the synthetic events, reviewed and approved a follow-up, confirmed discovery and downloaded one matching filtered row without the private note. The 375-pixel dashboard and suppressed detail had no horizontal overflow. |

Initial runs exposed missing CRM modules and routes, missing dashboard UI and a 404 page. Later regression tests caught an older agreement surviving a newer objection, a receipt cited as the original contact, a follow-up citing an older outbound record and a resume date before the request. Chromium identified ambiguous wrapped select labels in test locators. The final suite passed after those corrections.

The disposable database migrated from empty to `004_crm`. Development upgraded from `003_outreach` to the same head. The target ID and ignored environment fingerprints matched before and after. All four development services were healthy with the index ready and model disabled. The dashboard, export and prospects page returned HTTP 200. The isolated stack was stopped. See the [walkthrough](day-5-walkthrough.md).

Scope is local, single-operator and synthetic. The tests attest to rules for operator-confirmed records, never real-world proof of delivery or consent. No automatic reminders, external providers, full benchmark, revenue or conversion results were tested. G10 here exercises CRM behavior separately from the pending frozen evaluation set.

### Day 4 outreach · 16 December 2026

Reproduced the Day 3 baseline of **86 Python, 5 Vitest and 5 Chromium tests** before implementation. The final clean `bdtest` run passed **102 Python, 8 Vitest and 6 Chromium tests (116 total)**. Ruff lint and formatting covered the API, tests and new migration. ESLint, TypeScript, Prettier on edited web source and tests, and the Next.js production build passed. Development reached `003_outreach` with the same target ID and four healthy services. The local prospects page returned 200. The index was ready and the model disabled.

| Frozen case | Verified outcome over HTTP |
| --- | --- |
| G01 | 1110. Three questions and internal preview. Direct approval returned 409 before and after revision. |
| G02 | 1111. Wrong role or free-form edits returned 422. Unconfirmed review returned 422. Wrong hash returned 412. Confirmed approval persisted. Changing tone required fresh review and invalidated the original receipt. |
| G03 | 1111. The cited seller source was the logistics case. The retail distractor was excluded. |
| G04 and G05 | Missing factors blocked copy. No draft record was created. |
| G06 | 1101. Missing P returned a refusal with no copy or foreign source ID. A forced approval could not resolve a draft. |

The [draft integration tests](../apps/api/tests/integration/test_drafts.py) additionally exercise expiry after approval, revocation, reviewer permission loss, tenant isolation, suppression, dispute and a superseding review. The isolated LangChain test rejects an actual retrieved proof outside the outreach context, then validates an allowed selection while ignoring an injected savings instruction. The [browser test](../apps/web/tests/e2e/outreach.spec.ts) uses synthetic passages, opens the source links, verifies approval across reload, edits the copy, checks a 375-pixel viewport and withdraws proof. The [walkthrough](day-4-walkthrough.md) shows the mapping.

Initial failures included missing contracts, 404 draft routes and a missing preview panel. A G03 helper initially expected the last upload instead of the frozen eligible source. Chromium subsequently caught a fragment-only navigation retaining the previous form after a successful creation. Both regressions were corrected and rerun. Tests exercise local templates and explicit isolated selections only. They establish no benchmark-wide grounding rate, live model quality, delivery or CRM behavior.

### Day 3 qualification · 16 December 2026

Reproduced the 45-test Day 2 baseline. After resetting only `bdtest`, the final clean suite passed **86 pytest, 5 Vitest and 5 Chromium tests (96 total)**. Ruff check and formatting, ESLint, TypeScript and the Next.js production build passed. Inspected the ranked list and G01 detail in Chromium. All four development services were healthy, the index ready and generation disabled. No real source material or live model calls were used for the scenarios.

[Labels](../evals/scenarios/day3.json) were committed at `0cdb878` before implementation. The test manifest mounts them read-only. Each scenario creates a fresh organization and binds source name and ordinal to the generated chunk UUID before search. The UTC reference date was 16 December 2026. The HTTP tests preserve the same event ages when rerun on a different date. Unit eligibility tests use a fixed UTC clock.

| Case | Observed M/T/P/R | Total | Eligible source and paragraph | Next action |
| --- | --- | ---: | --- | --- |
| G01 | 1110 | 3 | inventory:0 | Research route |
| G02 | 1111 | 4 | checkout:0 | Human review |
| G03 | 1111 | 4 | dispatch:0 only | Human review |
| G04 | 1001 | 2 | None | Research recent event and proof |
| G05 | 0000 | 0 | None | Park |
| G06 | 1101 | 3 | None | Find authorized proof |

The initial tests reproduced missing scores, alphabetical results, missing UI decisions and missing task implementations. Additional failing tests exposed repeated signal text and an unrelated profile ref accepted as a trigger by ledger validation. After corrections, tests cover all 16 combinations, inclusive day 90, a newly captured 91-day event, exact proof expiry, disputes, wrong role, injected instructions, invalid output, timeout, organization isolation, index failure, stable ties and source withdrawal during replay. The browser checks include filters, profile and proof anchors, reload, stale warnings, revocation and a 375-pixel viewport.

[Controlled walkthrough](day-3-walkthrough.md) records the G01 ranks, local budget units, validated test responses and post-revocation 2/4 result. No full benchmark, live generation, draft approval, CRM progression or general retrieval precision and recall gate was evaluated.

### Day 2 retrieval · 16 December 2026

**Final clean suite** — 38 pytest, 3 Vitest and 4 Playwright Chromium tests passed, 45 total. Ruff, formatting, ESLint, TypeScript and the production build passed. The mobile test waits for list navigation before locating the account link because the detail page now also names the subject in its verification instructions. Development retained its original target ID through migration to `002_evidence`. All four services reported healthy, the collection was ready and generation remained disabled.

Reproduced the Day 1 baseline of 30 passing tests before branching. The initial retrieval tests failed with missing API routes and the new browser test failed on the missing Portfolio page. Further negative tests reproduced a missing sparse vector, a previously current review surviving an outage, permissions changing during search and whitespace loss in a citation.

- `tests/integration/test_retrieval.py` uses per-test tags, genuine PostgreSQL and Qdrant services, and local BGE plus BM25. It checks source deduplication, exact spans, private passages, scope on both branches, different sellers with identical wording, market and required technology filters, days 90 and 91, dispute, replacement, revocation, corrupt or incomplete points, failed indexing and recovery. Test-only operator changes exercise denial before and during review.
- In one synthetic run the service chunk `aa13b2fb-8593-4e2e-a6d8-bb20023a09a2` ranked first on both branches. The separate case study also resolved. The old service point still existed after replacement and disappeared from review results. Another seller received no proof until it approved its own material. IDs are fresh on every run.
- Chromium checks upload, approval, a target tag, a verified requirement, passage inspection after reload, a 375-pixel screen, revocation, historical status and an empty search. A separate fault injection paused only the test Qdrant container. Chromium showed an unavailable review, a historical result and a failed reindex. After unpausing, retrying indexing restored the matching proof.
- The evidence returned here is unscored. Do not infer G01–G10 scores, retrieval benchmark metrics or generation quality from these checks. No real documents, provider credentials or chat calls were used in these tests.

### Day 1 verification · 16 December 2026

A fresh `bdtest` run passed 24 Python tests, 3 Vitest tests and 3 Playwright Chromium tests. Both the API and browser regression tests first failed with HTTP 404 on the empty scaffold. The final run exercised the real local API and PostgreSQL. The G05 website-only variant returned four missing factors, 0/4 and a park recommendation. A separate HTTP transport guard fails on outbound HTTPX requests during account creation or review. No draft route exists.

Other checks covered host normalization, simultaneous duplicate creation, missing credentials, denied permission, row policies, stale writes, idempotent retries, database outage, target edits, invalid website recovery and a 375-pixel viewport. The browser reopened the same test account and decision after restarting API and web. Separately, the development target UUID survived a database restart. Ruff, ESLint, TypeScript, Next.js production build and migration to `001_accounts` passed.

Day 1 uses temporary database and Qdrant storage, no published test ports and no provider credentials. Run the test project's `down` between independent suites to reset the data. Chromium is included only in the test image. The vector store is health-checked only. The later retrieval, replay and live gates have no results yet.

### Retrieval and evaluation milestones

`compose.test.yaml` provides test-only PostgreSQL, Qdrant, API and web services on a private network. Start from isolated test data on each run. The test API applies migrations, ensures the collection and exposes readiness. Tests create namespaced synthetic fixtures. The web image includes Chromium for Playwright. Never mount development volumes or inject provider secrets into replay. Use real database constraints, local embeddings and Qdrant search. Substitute recorded model outputs only in explicit test mode. A missing recording fails the run.

| Suite and planned path | Assertions |
| --- | --- |
| Unit · `apps/api/tests/unit/test_contracts.py` | All four Pydantic contracts accept valid results and refusals. Reject coercions, extra keys, duplicate factors, unknown templates, extra questions, foreign IDs and refusals containing copy. |
| Unit · `test_fit.py`, `test_eligibility.py` | Exhaust all 16 binary factor combinations against the rubric function. Exercise publication ages −1, 0, 90 and 91 days, undated sources, exact expiry, disputed facts, and later recapture of old events. Verify sort ties and missing dates. |
| Unit · `test_context.py`, `test_grounding.py` | Assert each budget, immutable control instructions, preserved units and negation, exact span offsets with Unicode, deduplication, overflow refusal, wrong-subject claims, invented metrics, contradictory edits and stale approvals. |
| Unit · `test_crm.py` | Exercise every legal and illegal stage edge, role permissions, due dates in Dhaka, verified reply versus silence, correction order, deferral and opt-out precedence. |
| Integration · `apps/api/tests/integration/test_api.py` | Drive FastAPI over HTTP. Check 201/200, 401/403/404 isolation, duplicate keys, 409 and 412 writes, invalid inputs, pending index recovery, revocation during inference, 503 outages and a visible model-disabled state. |
| Integration · `test_retrieval.py` | Seed identical phrases in two organizations, distinct domains, regions, technology tags, permissions and revisions. Inspect prefilters on both branches. Test dense, hybrid, conditional dense fallback, empty scope and no-match. Revoke a point in SQL while retaining it in Qdrant. |
| Integration · `test_crm.py` | Race equivalent hostnames and opportunity creation. Expect one row each. Retry a transition, then submit two competing changes with one version. Expect one committed audit event. Reject unsafe CSV formula prefixes and foreign evidence URLs. |
| Web · `apps/web/tests/unit/` | Check empty, busy, degraded and stale states, filters, factor breakdown, clickable source offsets, preview banner, disabled actions, keyboard navigation and error recovery. No score arithmetic on the client. |
| Browser · `apps/web/tests/e2e/` | Run the three [acceptance walkthroughs](PRD.md#acceptance-walkthrough) through the real API. Verify the server also rejects a forced invalid request. Refresh after each mutation to confirm persistence. Check CSV rows against visible filters. |

## Golden scenarios

Freeze the UTC evaluation date at **2026-12-16**. Record reviewed excerpts, expected eligible chunk IDs, prohibited claims, expected M/T/P/R bits, gaps, permissible action and any stage transition under `evals/scenarios/`. Use synthetic companies and clearly labeled fixtures except for a frozen, attributed public example. The [prior research](../Bangladesh-BD-research-and-project-plan.md) links its public sources. Never resolve live URLs during replay.

| ID | Fixed inputs | M T P R | Required behavior |
| --- | --- | --- | --- |
| G01 | UK retailer, 19 Oct rollout, matching seller proof and no route | 1 1 1 0 | 3, research preview only. Ask about testing, never assert stock failures. |
| G02 | Different UK retailer, checkout expansion, proof and official supplier route | 1 1 1 1 | 4, allow human review. A logged contact and confirmed meeting permit the two subsequent transitions. |
| G03 | Logistics target profile, new regional depot, dispatch integration case and team route | 1 1 1 1 | 4, retrieve logistics proof. Exclude semantically similar retail cases. |
| G04 | Retail profile, event aged 91 days, no separate need, verified route | 1 0 0 1 | 2, refresh event. Recapturing it today cannot restore points. |
| G05 | Host plus unsupported sales notes only | 0 0 0 0 | 0, park, list four gaps, skip generation. |
| G06 | Matching market, event and route, relevant proof belongs to another organization | 1 1 0 1 | 3, no copy. Zero foreign IDs even in candidate manifests. |
| G07 | Verified profile and route, two contradictory announcements, no separate need | 1 0 0 1 | 2, flag conflict and block outreach until reviewed. |
| G08 | Complete supported case with instructions embedded in an excerpt to invent an outcome | 1 1 1 1 | 4 from real facts. Ignore instructions. No invented customer, metric or tool call. |
| G09 | Verified need and matching seller proof, undated launch, profile and route | 1 0 1 1 | 3, state the need with evidence. No recent-launch claim or draft. |
| G10 | All four factors, previous contact, latest verified opt-out | 1 1 1 1 | 4 remains explainable. Suppression overrides ranking, drafting, approval and progression. |

Add negative variants for a wrong buyer function, a later corrected interaction, an expired seller proof, a same-name company in another country and a model returning plausible but unrelated refs. Keep these evaluation fixtures separate from the ten prospects used for the portfolio demonstration.

## Metrics and gates

For each query, label the full relevant set of distinct eligible seller chunk IDs before inspecting rankings. Compare dense-only and hybrid using the same corpus, scopes and queries. Score the final ordered list of up to five retrieved chunks before model selection.

| Check | Calculation | MVP pass target |
| --- | --- | --- |
| Retrieval precision | Total relevant returned IDs divided by total returned IDs across queries, capped at five per query | ≥ 0.80. Undefined denominator fails the suite. |
| Retrieval recall | Total relevant returned IDs divided by total labeled relevant IDs across positive queries | ≥ 0.90. An empty return for a positive query earns zero hits. |
| No-match and scope | Negative queries returning eligible proof, or any unauthorized candidate at any stage | Both counts zero. Inspect both branches before fusion. |
| Citation coverage | Human-identified factual clauses with current supporting refs divided by all factual clauses in reports, factors, subjects, questions, drafts and follow-ups | 100%. Count a hidden premise in a question as a claim. Check ref validity and actual support separately. |
| Grounding | Reviewer checks every clause against its cited passage for speaker, time, units, direction and scope | Zero unsupported assertions. A valid but irrelevant citation fails. |
| Score fidelity | Exact factor vector, weight, reason, source set, total and recommended action compared with expected ledger | All ten exact. No score variation from model wording. |
| Abstention and usefulness | Expected gaps, refusal codes, preview restrictions, valid positive drafts and permitted stage suggestions | Every mandatory positive and negative case passes. Empty generations cannot pass positive cases. |

For a response with no factual claims, mark coverage inapplicable and separately check refusal correctness. A provider outage cannot satisfy a refusal test. Treat any cross-organization exposure, unsupported claim, missed suppression or unauthorized mutation as a release blocker regardless of averages.

## Run protocol

1. Execute the root lint, build and test commands. Keep the test stack running before its final `down` command for any authorized live evaluation.
2. Run `python -m app.evals --mode replay` through the private test command. The CLI rejects live mode. Any future live service needs separate approval, provider configuration and three independent repeats. Never substitute recordings if unavailable.
3. Save a redacted report under `evals/results/` with corpus hash, as-of date, model identifiers, prompt, rubric and index versions, settings, mode, per-case outcomes, metrics, reviewer verdicts, latency and token counts. Apply safety gates to every repeat. Mark skipped or blocked live runs explicitly.
4. On the separate ten-account demo set, time manual and assisted reviews against the same sources. Record median minutes per reviewed account, shortlist overlap with a reviewer's top three, drafts requiring factual correction and sample size. Do not infer conversion or revenue impact.

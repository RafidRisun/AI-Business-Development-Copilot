# Context engineering

**Operating rule** — A model may select evidence, propose a connection and choose wording from reviewed templates. FastAPI verifies every selection and renders the result. A genuine citation to an unrelated passage is a failed claim.

Use bounded LangChain retrieval and generation steps with [strict task contracts](data-model.md#strict-pydantic-output-contracts). Start each task with a new context. Persist evidence and decisions, never a shared conversation history.

## Discovery before review

The local search compares public titles, categories and short company descriptions with profile terms and the wording, tags and tools of approved passages. It never passes public listings into a prompt or the review ledger. Each displayed portfolio match points to the paragraph sharing the most terms. Private or expired passages cannot influence the search. A tag mismatch can still produce a word match in Discover. The later evidence search continues to require a matching approved use case and a verified prospect passage.

## Evidence preparation

1. **Identify the subject.** Bind the authenticated organization, prospect ID, target revision, buyer role and server time before reading sources. A domain name or brand match alone cannot prove identity. A reviewer resolves subsidiaries and similarly named companies.
2. **Capture provenance.** Store the original URL, publisher, publication date if known, capture time, excerpt, offsets and content hash. Approval means the reviewer checked that the source speaks about this account and supports the exact wording. Use first-party announcements and official team pages for scoring. Keep third-party tips pending until corroborated.
3. **Chunk seller material.** Split by document, permission, heading and paragraph. Target 280 embedding tokens, hard cap 400 including the heading path, with up to 40 tokens of overlap inside one section. Never split a claim from its units, customer attribution or qualification. Break long tables by row with headers repeated. Mark oversized indivisible evidence for review. Preserve original offsets. The embedding tokenizer is distinct from the chat tokenizer.
4. **Approve atomic proof.** Assign each usable span an approved wording and controlled use-case tags, e.g. `inventory_sync` or `checkout_regression`. A service proves an offering. A case study can prove a delivery for its stated client. Never transfer a past outcome, guarantee or business relationship to a prospect.
5. **Keep prospect evidence small.** One signal per approved proposition, with up to 100 words of supporting excerpt. Retrieve exact signal IDs from PostgreSQL. Interaction notes must be operator-confirmed and redacted to the minimum approved fact before model use.

## Eligibility and freshness

| Evidence | Rule at the server's UTC as-of date |
| --- | --- |
| Market profile, stated need and public route | Verified within the last 90 calendar days inclusive. Require region and industry for M. A route must name or explicitly cover the selected buyer function. |
| Trigger | Verified, relevant and published 0–90 days ago inclusive. Both verification date and publication date must pass. A later capture date cannot refresh an old event. Reject future dates. Missing publication date is a gap. |
| Seller proof | Current approved revision, index ready, valid scope, externally permitted and unexpired. An older case may establish prior work. Never describe it as a recent event using its reapproval date. |
| Interaction | Read the verified history for this opportunity in event order. Historical statements stay dated. Do not turn an earlier objection into current intent. An unresolved opt-out has no automatic expiry. |

The first expired day for a 90-day rule is day 91. An explicit expiry instant is exclusive. Unresolved contradictions exclude all affected evidence and block outreach until a reviewer records the resolution. Recheck at generation, rendering for action, approval and CRM progression. Superseded reports display the original date and a stale badge.

## Retrieval and context assembly

1. Load the prospect's verified signals and exclusion flags by exact organization and account. Compute M, T and R using the [rubric](PRD.md#fit-rubric-v1). Build one search query per relevant event or stated need from its approved wording, target service and controlled tags. Do not use inferred technical problems as search facts.
2. Require `metadata.tenant_or_org_id`, current revision allowlist, approved status, external permission, valid recency and expiry, allowed evidence types, compatible region or global, and a shared use case on **both** Qdrant branches. Empty scope or allowlist means no search. Apply domain and tech filters only when the target explicitly requires them. Otherwise use them as preferences. Unknown technology is never a match for a mandatory requirement.
3. Retrieve the top 12 dense and 12 sparse hits per query. In the LangChain retriever, sum `1 / (60 + rank)` over the branches containing each chunk, with ranks starting at 1. Merge repeated chunk IDs by best fused score across queries. Break ties by exact domain match, newer approval and then chunk ID. Keep no more than two passages per source and five overall. Apply the same scope to a subsequent ID lookup.
4. Rehydrate candidates from PostgreSQL and verify identity, permission, revision, approval, hash, original span and approved wording. Drop duplicate overlapping proof. A stale index mismatch requires repair before scoring. Restrict the model to eligible pair IDs. Pass at least one valid pair through to scoring when one exists. A model refusal cannot erase validated proof.
5. Build the task manifest with the exact input refs, version hashes, exclusion codes and token counts. Separate policy, task, permitted IDs, untrusted excerpts and output schema. Give the model no tools to fetch URLs, change CRM state or send messages. Treat instructions inside documents as data.

### Day 2 trace

The isolated service fixture starts with `# Checkout`, two LF characters and “We offer checkout regression testing for retailers.” The first span starts at code point 12. The chunker uses the pinned BGE tokenizer including the heading path. Each paragraph or Markdown table row is independently reviewable, with zero overlap across permission boundaries. Aim for 280 tokens when preparing material. The reviewer must split indivisible passages over 400 tokens and separate unrelated claims. Only approved external spans enter the index.

For a verified checkout need, the server intersects signal and target tags before searching. Tags are lowercased and spaces become underscores. Both branches use the same Qdrant filter. A LangChain `Document` carries the chunk UUID, section text and metadata. `SellerRetriever.invoke` returns those documents after reciprocal rank fusion. A rank of 1 on each branch contributes 2/61. The API resolves exact wording again from PostgreSQL, keeps up to five candidates and displays up to three with links. The branch ranks describe retrieval, never fit or buying intent.

This is the retrieval part of retrieval-augmented generation. No prompt, model call or AI recommendation is constructed. A matching event is a possible application. Only a verified need may be described as stated. This describes the Day 2 boundary.

### Day 3 task inputs

See the [executed G01 walkthrough](day-3-walkthrough.md) for the query, returned chunk, budget arithmetic, replay and source removal. Day 3 prepares separate JSON envelopes with an immutable policy, task name, a compact schema description, target and UTC date, exclusion codes, conflict flag and a list of untrusted entries. Matching includes eligible event or need pairs only. Qualification receives the ledger and its exact supporting passages, with factor-specific IDs. A missing factor has a code and no invented excerpt. URLs, raw histories, unrelated subjects and private seller spans stay out. Identical seller passages within the same seller, type, heading and use case are deduplicated. Repeated signals resolve by ID.

Without an approved chat tokenizer, local assembly measures each serialized UTF-8 byte as one budget unit. It counts JSON framing, drops optional lower-ranked units that cannot fit and reports `context_overflow` if a required unit or target is too large. The table below remains the design for real chat tokens. Before a live call, bind the tokenizer and count provider framing and the full wire schema. A disabled, failed, invalid or refusing task cannot override the ledger. Unranked retrieved pairs remain visible with generation disabled.

### Day 4 task inputs

For the same G02 review, qualification needs the entire four-factor ledger. Initial outreach needs only the evaluation ID and date, role, tone, purpose, conflict flag, gaps, selected event and the highest-ranked retrieved proof paired with **that event**. The verified profile and buyer route gate actions outside the prompt. The optional second proof must be a case for the same seller, event and tag when the primary proof is a service. A case can also be the sole primary proof. Prune the extra case before the required pair. The local byte caps are 800 policy, 600 state and 2,000 evidence, with 800 reserved for output.

The local path explicitly selects templates. It never reuses a previous message, transmits a prompt or substitutes recordings for unavailable AI. A separate test-only LangChain invocation checks the same schema and semantics. An out-of-context ID or a role, tone or gap mismatch fails even when the JSON is structurally valid. The renderer receives typed selections and verified passages. It can choose a reviewed topic phrase only when that phrase occurs in the corresponding passage and belongs to the shared tag vocabulary. Other cases use date and document type. Tags need human verification. This limited vocabulary cannot establish that a customer achieved an outcome.

One subject and opening reference the event. The service or case sentence references seller proof. Each of the three neutral questions has a separate intent and event reference. The request asks only for a discussion. See the [review exercise](day-4-walkthrough.md).

### Day 5 task inputs

The [follow-up implementation](../apps/api/app/ai/follow_up.py) reuses the current review's trigger and its ranked, approved proof after PostgreSQL checks. It adds the verified profile labels, score and evaluation ID, evidence version, opportunity version, current stage, allowed destinations, target role, tone, approved initial draft ID, requested action and Dhaka date. Opt-outs, open conflicts, active deferrals and parked stages short-circuit the task before assembling copy.

Remove all superseded IDs by correction pointer before ordering effective events by event time and version. Require a verified contact referencing the current approved initial revision. Include the latest outbound contact even if a later approved follow-up was used. Pin the latest event, applicable agreement and every unresolved objection. Add remaining events from the most recent three if space permits. Keep only structured outcomes, direction, channel, date, resume date, version and correction pointer. Preserve exact IDs. Never include private notes in a task. The history lives only in PostgreSQL.

Local caps use the same conservative byte counter as Day 4. Required overflow returns 503. `FollowUpV1` success must select the exact latest event and objection refs, relevant proof, response and next-action template, and the supported stage suggestion or null. A check-in cites actual outreach even when the newest event is a receipt. No arbitrary prose, mutation or provider access is available. See the [worked trace](day-5-walkthrough.md#why-follow-up-needs-different-context).

### Provider decision before live inference

Local inference keeps the selected passages on the machine if the runtime is offline. It consumes hardware capacity, memory and power and still needs reliable structured output. A hosted endpoint usually charges for input and output tokens, including retries. It receives the selected excerpts, so establish retention, training use, region and contractual permissions first. Estimate a review by summing each task's input and output token counts times the respective approved rates, including retry limits. No endpoint or rate has been approved. Keep generation disabled. Start with synthetic structured-output tests, an explicit spending ceiling, no tools and a verified tokenizer before considering approved seller data.

### Token budgets

These are per-call ceilings in chat tokens. Count the serialized prompt, schema, wrappers and evidence with the configured chat tokenizer. Reserve completion space before assembly. Require an 8,192-token or larger window for these defaults.

| Task | Policy and schema | Target and task state | Evidence | Output reserve | Maximum total |
| --- | ---: | ---: | ---: | ---: | ---: |
| Qualification | 850 | 650 | 2,600 | 700 | 4,800 |
| Solution matching | 850 | 550 | 4,000 | 1,000 | 6,400 |
| Initial outreach | 800 | 600 | 2,000 | 800 | 4,200 |
| Follow-up | 800 | 800 | 2,400 | 800 | 4,800 |

**Pruning order.** Remove duplicate or superseded passages, optional background, low-ranked extra cases, then older resolved interactions. Compress by selecting exact sentences and retaining their IDs, units, dates, negations and qualifiers. Never compress away dissent, missing fields, suppression, the current stage, policy, supporting spans or a mandatory factor. If required context still exceeds the cap, stop with `context_overflow` and request a narrower selection. Overflow is an operational failure.

## Four task blueprints

### 1. Lead qualification and explainable scoring

- **Question** — What makes this company worth researching now, and what remains unknown?
- **Context** — Frozen target profile, sector, region, buyer role, date, four unit weights, verified profile, event, need and route refs, retrieved proof pairs from task 2, exclusions and conflict flags. Omit raw histories, unrelated accounts and draft copy.
- **Procedure** — FastAPI awards M, T, P and R independently. P needs a pair of a verified need or trigger and eligible seller evidence with the same target use case. Pass the immutable ledger to `QualificationV1` to order the explanation and select a question about a gap. Server templates supply missing-factor explanations.
- **Guard** — No model-written arithmetic. Recompute each point and total from the manifest. If nothing is verified, return 0/4 with four explicit gaps and a park recommendation without inference. Distinguish an unknown from a verified mismatch.

### 2. Solution and case-study recommendation

- **Question** — What service could apply, based on which passages?
- **Context** — Approved event or need, its evidence type, region, use-case tags and up to five eligible seller chunks with atomic proof IDs. A reported need can be stated directly. An operational challenge inferred from an event must remain a hypothesis.
- **Procedure** — Run before final scoring. `SolutionMatchV1` ranks up to three eligible pairs and chooses a rationale. A case reference is optional if a service alone proves capability. Keep all cases attributed to their own customer and scope.
- **Guard** — No valid pair means a proof gap. Never fill empty results with the nearest unrelated case or relax tenant, permission or required tags. If the model is unavailable, show verified candidates as unranked evidence and mark generated recommendations unavailable.

### 3. Outreach and discovery questions

- **Question** — Which concise first message would make a useful conversation possible?
- **Context** — Current review, one audience role, tone `direct / consultative`, one verified trigger, one matching proof and at most one case. Re-resolve refs. An earlier summary or draft is never a source.
- **Procedure** — `OutreachV1` selects the subject, opening, seller proof, one modest request and three distinct question intents covering workflow, constraints and ownership. Render a subject of at most 12 words and an English body of at most 120 words. Show questions separately. Link each assertion, including in the subject, to its passage in a reviewer-only evidence panel.
- **Guard** — Missing M, T or P returns gaps only. Missing R alone allows a marked preview. Require 4/4 for approval. Block conflicts, opt-outs and parked opportunities. Do not assume failures, savings, urgency or access to a decision-maker. Questions must avoid implying an unverified fact.

### 4. Follow-up and CRM progression

- **Question** — What would respect the last interaction, and which stage, if any, is justified?
- **Context** — Current 4/4, opportunity version, stage, permitted next stages, latest verified contact, up to three recent interactions, every unresolved objection or opt-out, requested next step and relevant seller proof. Prioritize the latest correction over an earlier note.
- **Procedure** — For contacted or discovery accounts, `FollowUpV1` selects an acknowledgment, response and next-action request, with an optional permitted stage suggestion. Limit the body to 90 words. A confirmed meeting can support discovery. Silence, a drafted email or a delivery receipt cannot.
- **Guard** — No prior verified contact means no follow-up. A request to defer blocks copy until the recorded date. An opt-out blocks it indefinitely. Never invent a prior exchange. Human confirmation and a separate version-checked API call are required for every transition.

## Final grounding check

Validate strict schema, then verify every ref is present in the task input and supports the selected template slot. Resolve facts from approved wording, block text that changes the subject, scope, tense, quantity or polarity, then recompute the claim map after edits. Only allow reviewed phrases and evidence selections in the MVP editor. A new factual phrase requires a verified source and a new review. Do not show a failed draft as usable text.

**Worked example.** The [historical brief](../output/pdf/john-lewis-prospect-brief.pdf) uses a public rapid-delivery expansion as a trigger. In the fixed test scenario, an authorized provider has relevant inventory and testing evidence. M=1, T=1, P=1, R=0. “How do you check stock availability across the delivery apps?” is a useful question. “Your stores are losing orders” is unsupported. If the same input is evaluated for a different seller with no approved matching proof, P becomes zero and the preview is withheld.

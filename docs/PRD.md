# AI Business Development Copilot · Product requirements

**User** — A business development representative at a Bangladeshi software firm who researches international accounts, prepares outreach and records follow-ups. A reviewer may be the same operator in the local demo.

**Decision** — Which three prospects deserve attention this week, what evidence supports the recommendation, and what should the representative do next?

Start with ten UK retail prospects, e-commerce testing services, three to five approved portfolio documents and one or two public sources per prospect. These are demo targets. The data model supports other markets. Use English copy and display operator dates in Asia/Dhaka.

## Scope and assumptions

- Discover reads public listings and directories through fixed feeds. The operator chooses which companies to research. A reviewer opens first-party sources and verifies selected passages separately. There is no live crawl. A URL alone contributes no facts.
- Use one seller organization per local session. An organization's own approved materials are the only basis for claims about its capabilities. A public case study from another firm cannot become our success story.
- Start with job functions and public business contact routes. Never infer a named contact, personal address, spending intent, an existing defect or an agreed budget from an announcement.
- [Open decisions](PLANS.md#decisions-and-open-questions) include the actual seller corpus, model provider and deployment boundary. Until resolved, use declared test fixtures only in test runs.

## Journeys and acceptance

| ID | What the user does | Required result and observable acceptance test |
| --- | --- | --- |
| FR7 | Open Discover with a saved target or approved service. Compare remote jobs, freelance projects and potential clients. | Automatically search public feeds, explain the match with shared terms, show original links and surface source failures. Broaden the region without editing the target. Adding a client explicitly creates or opens a prospect by domain only. Never apply, bid, contact, verify a signal or change a stage from a listing. |
| FR1 | On Portfolio, upload a text or Markdown service description or case study, identify the seller, tag use cases, review proof and approve a revision. | Display section, excerpt, revision and publication permission. One identical upload creates no duplicate chunks. Replacing or revoking a revision immediately excludes its old proof. Indexing failure shows a retry action. |
| FR2 | On Prospects, set the target region, industry, service and buyer role. Add an account by website host. Paste dated source excerpts, identify the subject and verify or dispute each fact. | Filter by region, industry, status, freshness and fit. Show source links, dates and missing fields. A duplicate host opens the existing record. A conflicting or undated event earns no event point. |
| FR3 | Run a review. Compare a verified event or stated need against the seller's services and case studies. | Show up to three recommendations with a prospect passage, a seller passage and a reason for each pairing. Distinguish a possible test scenario from a reported failure. Return a gap if none match. |
| FR4 | Inspect a ranked shortlist and open a prospect brief. | Show four factor decisions, supporting passages, gaps, rubric version, review date and next action. Recompute the same result from the saved ledger. Inspect each citation in one click. |
| FR5 | Select a buyer role and tone. Generate, revise and approve a short English email and three discovery questions. | Show an internal evidence map for each factual clause. A missing route permits a research preview only. Unverified edits invalidate approval. No send action exists. |
| FR6 | Open the CRM dashboard, assign an owner, add a dated interaction or objection, request a follow-up and confirm a permitted stage change. | Show stage counts, due and overdue tasks, owner, last activity and next action. A suggestion changes nothing until confirmed. Reject stale writes and duplicate active leads. Export the filtered pipeline to CSV. |

## Fit rubric v1

**Day 5 boundary.** Representatives can inspect scorecards, the filtered shortlist and up to three unranked evidence pairs. They can prepare and approve reviewed template copy. The selected trigger must have a matching retrieved pair. Proof for a separate need can earn P but cannot substantiate that opening. The shortlist ranks up to three current, undisputed, unsuppressed research or review candidates. The pipeline tracks operator decisions separately. Live model calls and delivery remain disabled.

FastAPI assigns one point per supported factor. An unknown or failed factor earns zero with a reason. Never rescale around missing inputs. A score measures research fit. It cannot estimate a purchase probability.

| Factor | Weight | Evidence needed |
| --- | --- | --- |
| M · Market | 1 | Verified company profile supports both target region and industry. User-entered labels alone do not qualify. |
| T · Trigger | 1 | Verified, relevant business event published within 90 days and linked to a target use case. |
| P · Proof | 1 | An approved, externally usable seller chunk retrieved for this review matches a verified trigger or stated need through a shared target use case. A verified need may support P even if T is absent. |
| R · Route | 1 | A verified public route to the relevant team or supplier process for the buyer role. A guessed email or generic homepage earns zero. |

- **4/4** enters review for outreach. **2–3/4** calls for more research. **0–1/4** recommends parking. These are suggestions. No automatic CRM writes.
- **Missing M, T or P** blocks personalized copy and returns the missing evidence list. With M, T and P but no R, allow a clearly marked internal preview. A material unresolved contradiction or a do-not-contact instruction blocks all copy and approval.
- Show current evaluations first by total descending, newest eligible event descending with missing dates last, then canonical host ascending. Suppressed, stale or unevaluated accounts stay outside the actionable shortlist. Fewer than three eligible accounts is a valid result.
- Approval requires a current 4/4, no blocking gaps and a human check of the exact revision and its evidence. Any subsequent material edit, expiry or revocation invalidates the approval. Historical decisions remain readable.

## CRM rules

Each prospect has at most one opportunity for the MVP. Creating it is an explicit action. Require an owner, next action and due date for every active stage. Store an actor, timestamp, previous and new stage, reason and evidence reference for each transition.

| Current stage | Allowed next stage | Server check in addition to human confirmation |
| --- | --- | --- |
| New record | `research` | Resolve the prospect and deduplicate the opportunity. |
| `research` | `qualified` | Current 4/4 review with no conflicts or suppression. |
| `qualified` | `contacted` | Current approved draft and verified log of actual external outreach. Approval alone proves no contact. |
| `contacted` | `discovery` | Verified reply agreeing to a discussion or confirmed meeting record. |
| Any active stage | `parked` | Record a reason. Stop reminders and draft generation. |
| `parked` | `research` | Record a reopening reason, clear suppression only through verified correction and set a new next action. |

Expiry flags the opportunity for re-review and blocks new outreach. Preserve its recorded history. A verified opt-out immediately suppresses further outreach in every stage. Human operators can still park it.

**FR6 implementation.** Reopening returns the record to research only. Any opt-out remains in force. While suppressed, a reviewer can correct the record or park it but cannot qualify, approve copy or progress the sale. For deferrals require an exact date on or after the event's Dhaka date. Resume at the latest effective date if all other checks pass. A later objection or deferral requires renewed agreement before discovery. A conflict blocks contact until corrected. The system relies on human attestation to external facts and cannot verify mailbox delivery independently.

Stage counts use the selected owner and due category. Row totals, overdue and due-today indicators and CSV use all applied filters. A task date remains visible while paused. No alerts are dispatched. CSV includes public evidence URLs only for current scores. Historical scores stay available through the prospect brief.

## Non-goals

No autonomous browsing, bulk enrichment, scraping, contact harvesting, auto-send, external CRM sync, revenue forecasting, contract closing, tender generation, scanned-document OCR, multilingual generation or model fine-tuning. The local demo is outside the scope of a public multi-user deployment.

## Acceptance walkthrough

1. Reproduce the [earlier UK retail brief](../output/pdf/john-lewis-prospect-brief.pdf) using a fixed historical date and a seller authorized for the cited work in a test scenario. Expect M/T/P present, R missing, **3/4**, three neutral questions and an unapprovable preview. Never attribute another seller's work to the operator.
2. Use a separate verified 4/4 fixture. Approve the reviewed copy, record a manual contact, log a reply and advance to discovery. Repeat with an unsupported edit and expect rejection.
3. Show a parked account and a stale account. Export only the filtered rows with evidence links. Compare manual and assisted review time, shortlist agreement and correction counts using [testing and evals](testing-and-evals.md). Report measured results only.

# From a reviewed source to a human decision

This exercise uses the [synthetic labels](../evals/scenarios/day3.json) in the private test stack. The examples use the frozen date of 16 December 2026. The HTTP tests preserve event ages on later runs. There is no seller intake in the development workspace, no live chat request and no sending step in this exercise.

## 1. Compare the same prospect across tasks

G02 is a UK retail account. A reviewer verified a checkout expansion, the company profile and a supplier route for QA. The seller approved a service passage. Qdrant returned that passage under the organization and tag filters. LangChain combined dense and sparse retrieval. PostgreSQL verified the current version and exact span.

| Task | Evidence it needs | What FastAPI checks |
| --- | --- | --- |
| Solution matching | Event and eligible seller candidates | Same subject, use case and permitted source |
| Qualification | Profile, event, proof pair and buyer route | All four factor decisions and their exact refs |
| Initial outreach | One event and its matching service, optionally a related case | Current review, role, tone, allowed selections and claim support |

This is retrieval-augmented generation with a constrained local renderer. The review supplies the retrieval results. The outreach request rechecks them, discards irrelevant material and starts a fresh task. The model has no access to state changes. In the isolated replay, a LangChain runnable supplies a selection. Outside replay, the operator selects reviewed template wording with live AI disabled.

## 2. Inspect the email

Choose QA and direct tone. The G02 event reads “We expanded online checkout to more stores.” Its publication date is 1 December. The seller proof reads “We offer checkout regression testing for retailers.”

**Regarding your online checkout update**

> Hello,
>
> I'm writing about your 1 December 2026 update. Our service description discusses checkout regression testing.
>
> Would you be open to a brief discussion?

| Link in the evidence map | Why the words are allowed |
| --- | --- |
| Subject source | The event contains the reviewed phrase “online checkout”. |
| Opening source | The event's publication date supplies the date. |
| Seller passage | The approved service span contains “checkout regression testing”. No customer result is implied. |

The request contains no factual premise. Check the public route separately in the scorecard. The reviewer-only map and questions stay outside the email.

1. Which checkout steps would you test first after a change?
2. What constraints, if any, would shape that testing?
3. Who would be best placed to decide what to test?

The [contract](../apps/api/app/ai/contracts.py) permits exactly one workflow, constraints and ownership question in any order. A fourth question fails validation. A syntactically valid proof UUID can still fail [grounding](../apps/api/app/ai/grounding.py). The replay test retrieves two genuine proofs and substitutes the second for the single permitted proof. The task rejects the selection. Embedded instructions to promise savings cannot supply wording.

## 3. Change a single condition

| Scenario | Result |
| --- | --- |
| G01 · 1110 | Preview and three questions. Approval returns 409 even after changing tone. |
| G02 · 1111 | Confirm the exact copy and sources. Approve, reload, revise, and observe a new unapproved revision. Reusing the first approval request returns 412. |
| G06 · 1101 | Only another organization has comparable proof. Return P as a gap, with no email, questions or draft row. |

Expiry, replacement, withdrawal, suppression and a superseding evaluation can invalidate an approval without editing the words. The original decision remains in PostgreSQL. The historical view withholds copy.

## 4. Repeat in isolation

Start the [private test stack](../AGENTS.md#test-and-evaluate). These commands run the focused API checks and a Chromium exercise against the running Next.js app. Expect sixteen Python passes and one browser pass. The browser uses an isolated synthetic account, checks links to both sources and exercises a 375-pixel viewport. Use the documented test teardown afterward.

```powershell
docker compose -p bdtest -f compose.test.yaml exec -T api python -m pytest -q tests/unit/test_grounding.py tests/integration/test_drafts.py
docker compose -p bdtest -f compose.test.yaml exec -T web npm run test:e2e -- outreach.spec.ts
```

**Interview exercise.** Why can G01 show an internal preview while G06 cannot, even though both score 3/4? Identify which missing factor affects permission to approve and which affects the truth of the email.

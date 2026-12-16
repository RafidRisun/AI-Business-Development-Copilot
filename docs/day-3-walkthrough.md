# Explain a decision from the source up

**Controlled G01 review · 16 December 2026 UTC.** This walkthrough uses [synthetic test material](../evals/scenarios/day3.json). The browser and API exercised the actual local system. Only the two JSON responses in the separate replay were supplied by the test. No provider received a prompt.

```mermaid
flowchart TD
    A["Verified UK profile and rollout"] --> B["Scoped event query"]
    B --> C["Qdrant dense + BM25"]
    C --> D["LangChain rank fusion"]
    D --> E["PostgreSQL checks exact evidence"]
    E --> F["SolutionMatchV1 context"]
    E --> G["Eligible pairs"]
    F --> H["Optional validated selection"]
    G --> I["FastAPI M + T + P + R"]
    A --> I
    I --> J["QualificationV1 context"]
    J --> K["Optional explanation order and question"]
    H --> L["Recheck and save"]
    K --> L
    I --> L
    L --> M["Scorecard and shortlist"]
```

## 1. Identify the buyer and the decision

The synthetic target is GB, retail, integration testing, QA, use case `inventory`, required domain `retail`. A reviewer verified the profile “We operate UK retail stores.” and the announcement “We expanded rapid delivery to 12 more stores.” published 19 October. There is no team page. The seller approved “We test inventory synchronization across delivery apps.” as a service. No case study or outcome is implied.

A URL identifies the account. A reviewer still has to check the excerpt and assign accurate tags. [Signal eligibility](../apps/api/app/prospects/signals.py) tests review age and, for events, publication age in UTC. This event was 58 days old. A new capture of a 91-day-old announcement fails even if verification happened today. An unrelated verified need can earn proof through its own search only if it shares a target tag.

## 2. Retrieve the minimum relevant material

Retrieval-augmented generation (RAG) supplies selected source passages to a model at request time. Here retrieval can complete independently. LangChain coordinates a bounded search and, in replay, invokes the test response function. There are no tools for reading a URL, contacting anyone or editing records.

[Search](../apps/api/app/ai/retrieval.py) joins the excerpt, service and intersected tags into one query.

```text
We expanded rapid delivery to 12 more stores. Integration testing inventory
```

Dense search compares semantic vectors. Sparse BM25 rewards terms shared with the passage. Each branch takes up to 12 under identical constraints. Filtering first keeps an unauthorized hit from displacing an authorized one. Require the organization, active revision allowlist, approval, external permission, embedding version, evidence type, approval time, expiry, GB or global, shared tag and the explicitly required retail domain. No technology requirement applies here.

In one executed run, chunk `7318ed86-485c-43b0-983c-5db997f0adf8` (inventory paragraph 0, offsets [12, 67)) was first on both branches. Reciprocal rank fusion gave it `1/61 + 1/61 ≈ 0.03279`. This value orders candidate documents. It has no units of business fit. IDs change on each run. [PostgreSQL resolution](../apps/api/app/portfolio/store.py) checks approval, offsets, hash and wording. A damaged index produces a retryable 503. A healthy search with zero eligible hits produces a gap.

## 3. Build two contexts

A context window holds the input **and** response. [Assembly](../apps/api/app/ai/context.py) reserves output first, frames the instructions separately from untrusted excerpts and keeps only complete passages. A repeated signal can be cited by ID after its first occurrence. Extra lower-ranked evidence may be dropped. Required overflow stops that task and leaves the deterministic ledger available.

| Task | Included | Excluded | Measured policy + state + evidence + reserve | Ceiling |
| --- | --- | --- | --- | --- |
| Matching | Target, date, event, service, shared tag, relation and IDs | Profile prose, URLs, route history, unrelated sellers | 522 + 240 + 508 + 1,000 = 2,270 | 6,400 |
| Qualification | Target, profile, event, supporting pair, factor points and missing R | Other candidates, drafts, raw history, duplicate event wording | 469 + 316 + 866 + 700 = 2,351 | 4,800 |

These are conservative **UTF-8 byte units** for the local serialized envelopes, including output allowances. They are not measured chat tokens or a cost estimate. Under D7, use the approved chat tokenizer on the full provider request including schema and wrappers, check the context window of at least 8,192 tokens and enforce a spending cap. The embedding tokenizer measures a different input.

## 4. Validate meaning and compute fit

[Pydantic contracts](../apps/api/app/ai/contracts.py) restrict output to known fields and templates. A refusal requires gaps and omits the result. A successful [match](../apps/api/app/ai/matching.py) must cite the exact permitted pair and tag. A launch can support only `possible_application` with `event_hypothesis`. A forced `stated_need`, invented metric or foreign proof fails validation. Instructions inside a document remain data. Restricting the output vocabulary limits expressiveness and makes the evidence mapping checkable.

| Point | Evidence bound by FastAPI | Interpretation |
| --- | --- | --- |
| M = 1 | Profile signal → profile source | Both target fields match. |
| T = 1 | Event signal → dated announcement | Recent, verified and tagged for inventory. |
| P = 1 | Same event **and** seller proof → exact service paragraph | Testing is a possible application. No reported stock failure. |
| R = 0 | No verified route | Find the official supplier or QA team page. |

[Fit](../apps/api/app/reviews/fit.py) sums to **3/4, research further**. This measures evidence coverage for a sales decision. It does not predict a purchase. Open **Trigger source** or **Seller proof** to inspect the corresponding passage. A link from the latter opens its portfolio paragraph. Source identities, version, hashes, spans, expiry and factor permissions remain in the manifest.

The normal review made zero model calls. In [the isolated G01 replay](../apps/api/tests/integration/test_retrieval.py), a test function supplied a matching selection and then reversed the factor order and selected R as the next research question. [Qualification validation](../apps/api/app/ai/qualification.py) compared every citation to the frozen ledger. Both tasks returned `ok`. The points stayed 1110. Withdrawing the only seller source made the saved review historical. A fresh search returned no pair, **1100 = 2/4**. Rechecking the source matters even if its vector survives.

## 5. Repeat the exercise

With the isolated services running, this command runs only the six synthetic cases and prints their test trace. Expect six passes and a fresh opaque G01 chunk ID. Use the [test setup and teardown](../AGENTS.md#test-and-evaluate).

```powershell
docker compose -p bdtest -f compose.test.yaml exec -T api python -m pytest -q -s tests/integration/test_retrieval.py -k golden
```

Predict G04 after adding a separate verified checkout need and retaining approved checkout proof. Then try a new test variant alongside the frozen labels. The expected change is 1001 → 1011. Proof becomes supportable while the original announcement stays stale.

For retrieval evaluation, precision asks how many returned chunks were relevant. Recall asks how many labeled relevant chunks were found. The six cases check exact IDs, including the logistics distractor and an unauthorized seller. They cannot establish the full benchmark thresholds. Keep the larger dense-versus-hybrid comparison for Days 6–7.

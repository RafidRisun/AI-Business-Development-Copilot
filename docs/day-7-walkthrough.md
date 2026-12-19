# Day 7 · From shortlist to a checked CSV

**For an independent review, open [the paired study](../evals/paired-review.html) locally before reading the results or watching the film.** Use an unbriefed reviewer if you already know the shortlist. Both review sheets work offline in a browser. No login or Docker session is needed. Refreshing clears unfinished work.

## What the evidence permits

[Watch the 90-second WebM](../evals/results/day7.webm) locally. Fifteen captioned browser captures show a synthetic single-operator exercise. The final view summarizes measurements. Confirmations are simulated. The application sends nothing.

| Time | What to inspect |
| --- | --- |
| 0–12 s | Three approved services and ten fictional UK retailers. Bracken Lane, Heath Home and Cedar Basket lead. Fen Market also earned four points. Its event was exactly 90 days old, so the newer events won the ties. |
| 12–24 s | Alder Row recently introduced stock updates. Its verified market, event and approved testing service give 1110. The three questions can guide research. The missing route blocks approval, including a direct API request. |
| 24–48 s | Bracken Lane added gift cards. Open the buyer passage, seller service and QA supplier form. They support the update, testing capability and route. They say nothing about payment failures. |
| 48–60 s | The simulated reviewer checks the exact wording and confirms revision 1. The receipt persists after reload. Approval supplies no evidence of contact. |
| 60–78 s | Dune Loom has only a profile and is explicitly parked. Elm Arcade's event was already 91 days old. Withdrawing the profile after measurement makes the entire 2/4 review historical. The board distinguishes parked, stale and qualified. |
| 78–90 s | Filter to qualified. The [download](../evals/results/day7-qualified.csv) has one row for Bracken Lane, with links to the synthetic about page and supplier route. The summary separates retrieval from portfolio timings. |

## Why the evidence changes by task

For Bracken Lane, LangChain asks Qdrant for approved seller evidence within the allowed organization, revision, market, retail domain and checkout tag. Dense search uses meaning and BM25 uses terms. Rank fusion combines the lists. PostgreSQL checks whether the returned evidence is still current and usable.

That retrieval step supplies the context for retrieval-augmented generation (RAG). The fit ledger needs all four factors. The email template needs a smaller set, including the event and the retrieved proof paired with that event. The buyer route controls approval outside the wording task. A model cannot add points. Live generation stayed disabled throughout.

## Read the two experiments separately

**Retrieval.** The [paired replay](../evals/results/day7-replay.json) reproduced Day 6. Dense recall again missed 90%. Hybrid found 17 relevant passages out of 19 returned (precision 89.47%) and 18 expected (recall 94.44%). [Follow the missed gateway passage](day-6-walkthrough.md#follow-one-missed-match). The portfolio does not expand that benchmark. Each eligible portfolio tag has just one service.

**Portfolio.** The [sample](../apps/web/tests/portfolio/sample.json) and expected order were fixed at `7dfd9c8`. All ten vectors matched. [Recorded measurements](../evals/results/day7-portfolio.json) are taken before parking or revocation. The median API review was (185 + 186) / 2 = **185.5 ms**. Earlier runs measured 73.5 and 150 ms. The final run overlapped other build work. This is a local observation with variable host load. It excludes human reading, verification and drafting. It cannot establish time saved.

## Human checks still needed

- **[Paired study](../evals/paired-review.html)** uses a snapshot of the same ten inputs. Assess M/T/P/R, choose three accounts and lock the choices. The assisted pass reverses the order and reveals the saved reasons and proof. The final step asks whether each of six copies requires factual correction. Export only after completing both passes. The trial measures working with prepared evidence. It excludes intake, API waiting, shortlist selection and copy audit from both timers. Repeated exposure can influence results.
- **[Clause review](../evals/clause-review.html)** contains the 15 synthetic replay decisions, including the pre-suppression copy for G10 and the corrected interaction on N02. Count claims in the ledger and every piece of copy. Include premises hidden in questions. For each case distinguish current refs from sources that actually support the claim. The page reports supported clauses divided by all claims. Count zero only after inspecting a claim-free response. An unsupported assertion blocks release regardless of the average.

Both sheets are snapshots of the 16 December UTC run. Their data comes from explicit synthetic inputs and observed responses. They omit raw prompts, database IDs and private notes. The browser tests used disposable choices to verify the forms. No human measurements are recorded. Store completed verdicts privately. D6 and D7 remain open.

## Reproduce the recording

Use PowerShell from the repository root. Finish and inspect the [isolated benchmark](../AGENTS.md#test-and-evaluate) and run its teardown first. Run the following separately. The first command creates an empty private stack. The API migrates temporary PostgreSQL storage and creates the local Qdrant collection. Wait for four healthy services.

```powershell
docker compose -p bdtest -f compose.test.yaml up -d --build --wait db qdrant api web
```

The first process checks the empty test environment, exercises HTTP review and drafting, and writes the measurements inside the test web container. The copy command supplies the checked replay for the closing view. The remaining processes validate the browser flow and encode the views using Playwright's local FFmpeg. Stop on any failure. Success prints a verified duration of 90 seconds.

```powershell
docker compose -p bdtest -f compose.test.yaml exec -T web node tests/portfolio/review.mjs
docker compose -p bdtest -f compose.test.yaml cp evals/results/day7-replay.json web:/tmp/day7/replay.json
docker compose -p bdtest -f compose.test.yaml exec -T web node tests/portfolio/walkthrough.mjs
docker compose -p bdtest -f compose.test.yaml exec -T web node tests/portfolio/movie.mjs
```

Copy the results to a new ignored directory and inspect the video, CSV and JSON. Teardown removes the private services and temporary storage. Leave development running.

```powershell
$dir = "tmp/portfolio-" + [guid]::NewGuid().ToString()
New-Item -ItemType Directory -Path $dir -Force | Out-Null
docker compose -p bdtest -f compose.test.yaml cp web:/tmp/day7/. $dir
docker compose -p bdtest -f compose.test.yaml down
```

**Exercise.** Fen Market has the same score as Bracken Lane. What happens to its trigger, proof and approval eligibility tomorrow if there is no separate verified need? Explain why an existing approval could never establish contact.

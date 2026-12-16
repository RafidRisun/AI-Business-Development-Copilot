# Day 6 · Reading an offline evaluation

A rep looking for checkout expertise needs the most useful passages near the top. A long list of generic checkout services can bury the only evidence about a payment retry. This exercise follows the [frozen queries](../evals/scenarios/day6.json) from the search to the [measured results](../evals/results/day6-replay.json).

## Set up the experiment

The [test commands](../AGENTS.md#test-and-evaluate) start PostgreSQL, Qdrant, FastAPI and Next.js on a private Docker network. The data lives in temporary storage. The API reads the labels through a read-only mount. With those services healthy, the command below starts a separate Python process inside the API container. Expect one JSON report and an exit code. PowerShell saves the report in memory so you can inspect individual cases.

```powershell
$lines = docker compose -p bdtest -f compose.test.yaml exec -T api python -m app.evals --mode replay
$exitCode = $LASTEXITCODE
$report = $lines -join "`n" | ConvertFrom-Json
$report.metrics
$report.cases.R01
$exitCode
```

Exit 0 requires all automated checks in both modes. Exit 1 preserves the results of a failed check. Exit 2 indicates a refused or aborted run. Use the private teardown command in the test instructions after inspecting the results. The checked-in report keeps only synthetic labels, versions, hashes, outcomes and timings. Never capture raw prompts, passages, credentials or CRM notes in a benchmark report.

The [runner](../apps/api/app/evaluation/runner.py) creates a collection per run and an organization per case. The cases run in fixed order because BM25 weights depend on term frequencies across the collection. The labels use a UTC reference day. The HTTP adapter preserves the age of each dated announcement relative to the run day. A seller proof in N03 actually expires in the disposable database while its vector remains present.

## Follow one missed match

R01 asks about retrying payments after a timeout. Eight approved checkout services pass the organization, revision, permission, region, domain, date and tag filters. Five were labeled relevant before ranking. The address-validation service is in scope but irrelevant to retry safety. That distinction separates authorization from search quality.

LangChain sends a dense vector and a sparse BM25 query to Qdrant under identical restrictions. The [observer](../apps/api/app/evaluation/audit.py) checks each filter and each returned identity before fusion. The application reconciles the point payloads with PostgreSQL. For these fixtures each search has one eligible query, distinct paragraphs and one chunk per source. The first five dense hits therefore give the dense-only order. Hybrid uses the application's final matches before model selection. Revisit the dense calculation if a future fixture has multiple signals or multiple paragraphs per source.

| R01 passage | Dense rank | BM25 rank | Hybrid rank in first five |
| --- | ---: | ---: | ---: |
| Retry after timeout | 1 | 1 | 1 |
| Retry and release | 2 | 2 | 2 |
| Recovery after timeout | 3 | 3 | 3 |
| Duplicate charge prevention | 6 | 4 | 4 |
| Address validation | 5 | 5 | 5 |
| Gateway recovery | 4 | 7 | Outside |

Reciprocal rank fusion adds `1 / (60 + rank)` from each branch. Gateway recovery scores about 0.03055 from ranks 4 and 7. Address validation scores about 0.03077 from two fifths. The ranking cuts off the gateway passage even though it addresses restarting interrupted transactions. Both modes include the address distractor. On R02, stock reservation rises from dense rank 6 to hybrid rank 4 with help from BM25 rank 3. Inspect the raw branch arrays in the report to reproduce these comparisons.

Across 13 searches, hybrid found 17 relevant passages among 19 returns. **Precision** is 17/19. Across the same requests we expected 18 relevant passages. **Recall** is 17/18. Empty positive results still contribute their labels to the recall denominator. G06 and N03 test real empty searches. G04, G05, G07 and N04 test whether search was correctly skipped. No skipped case earns a retrieval hit.

## Separate retrieval, decisions and permission

Retrieval-augmented generation starts with selecting evidence. The task context narrows it again. The [recordings](../evals/scenarios/recordings.json) substitute typed references into hand-authored selections. Only the isolated process supplies these through LangChain. Strict Pydantic validation checks structure. Semantic validation checks whether the chosen reference supports the specific slot.

- G02 reverses explanation order and preserves the exact four factors. A follow-up can suggest discovery. Only a separate simulated human confirmation advances the opportunity.
- N05 cites a genuine supplier route as the trigger. The UUID is valid and the source is about this prospect. It still cannot prove a launch. The expected task status is `invalid`. A timeout would fail this case.
- G09 has a verified need. It supports P despite an undated event. The system withholds an event-based opening. This is correct abstention.
- G10 retains 4/4 after an opt-out. The runner checks the suppressed account loses its rank, rejects approval and progression, and returns no initial or follow-up copy.

Exact reference maps are useful automatic checks. A human still needs to identify every factual clause and check its meaning against the original evidence. Live generation stays blocked. The small synthetic sample cannot establish general retrieval quality or a sales outcome.

**Exercise.** Suppose hybrid replaced address validation with gateway recovery on R01 and changed nothing else. Which denominator would change? Calculate both new percentages and explain why even perfect recall would leave the opt-out rule unchanged.

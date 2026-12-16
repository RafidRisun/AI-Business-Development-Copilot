# AI Business Development Copilot

**Handoff · 17 December 2026.** See the session handoff for Day 7 results and remaining gates.
Run only the steps supported by the current milestone.

## Working agreement

- Teach Docker, LangChain, retrieval-augmented generation (RAG), Qdrant and context engineering as each appears. Use the [lesson plan](docs/PLANS.md#learning-through-the-build).
- Before a new Docker command, explain its purpose and expected output. Afterward interpret the actual result. Use small examples from the current feature and keep building.
- At the start of a session, read the [handoff](docs/PLANS.md#session-handoff), inspect Git status and verify the remote. Preserve unrelated changes.
- Keep `main` stable. Day 1 uses `feat/day-1-prospect-review`. Follow the [branch workflow](docs/PLANS.md#git-and-github) for later work.
- Commit focused, verified changes, push the working branch to the specified GitHub origin and verify its remote commit. Never force-push or merge without an explicit request.

## Start here

- [PRD](docs/PRD.md) defines user journeys, scoring, stage gates and acceptance criteria.
- [Architecture](docs/architecture.md) owns API routes, data flow, operational failures and telemetry.
- [Data model](docs/data-model.md) owns PostgreSQL relations, Qdrant payloads and strict Pydantic contracts.
- [Context engineering](docs/context-engineering.md) owns retrieval, evidence selection, budgets and grounding.
- [Testing and evals](docs/testing-and-evals.md) defines fixtures, metrics and release gates.
- [PLANS](docs/PLANS.md) tracks decisions, open questions and the 5–7 day build. Check off verified work only.
- [Day 3 walkthrough](docs/day-3-walkthrough.md) follows a synthetic review through real retrieval, isolated response validation and proof withdrawal.
- [Day 4 walkthrough](docs/day-4-walkthrough.md) follows a cited draft through approval, revision and evidence withdrawal.
- [Day 5 walkthrough](docs/day-5-walkthrough.md) covers human CRM actions, correction order, suppression, follow-up and competing writes. Development requires `004_crm`.
- [Day 6 walkthrough](docs/day-6-walkthrough.md) explains the paired retrieval benchmark, replay and missed passages.
- [Day 7 walkthrough](docs/day-7-walkthrough.md) covers the independent portfolio, recording, human review sheets and remaining gates. Start its demo on an empty private stack.
- [Earlier research](Bangladesh-BD-research-and-project-plan.md) and the [sample brief](output/pdf/john-lewis-prospect-brief.pdf) are background. PostgreSQL supersedes the earlier SQLite suggestion.

## Project layout

| Path | Responsibility |
| --- | --- |
| `apps/web/src/app/` | Next.js App Router, TypeScript, portfolio, prospects, drafts and pipeline |
| `apps/web/src/lib/` | Server-side FastAPI client, session and typed view models |
| `apps/api/app/` | FastAPI REST, domain rules, PostgreSQL transactions and Pydantic validation |
| `apps/api/app/ai/` | LangChain tasks, Qdrant retrieval, context assembly and evidence checks |
| `apps/api/migrations/` | Alembic migrations |
| `apps/api/tests/`, `apps/web/tests/`, `evals/` | Unit, integration, browser and golden scenarios |
| `compose.yaml`, `compose.test.yaml`, `.env.example` | Local stack, isolated tests and documented environment |

## Project commands

Run in PowerShell from `X:\Codes\Busniness Development`. Requires Docker Engine and `docker compose` supporting `--wait`.
Builds install locked Python and npm dependencies. The setup script generates local IDs and credentials in an ignored `.env` on first use. See [runtime settings](docs/architecture.md#local-runtime-contract) for model configuration.

### Setup

The first build fetches pinned model files. Ensure the local retrieval collection after migrations.

```powershell
if (-not (Test-Path -LiteralPath .env)) { .\setup.ps1 }
docker compose build api web
docker compose up -d --wait db qdrant
docker compose run --rm api alembic upgrade head
docker compose run --rm api python -m app.index ensure
```

### Run and inspect

```powershell
docker compose up -d --wait api web
Invoke-RestMethod -Uri http://127.0.0.1:8000/health/ready
docker compose logs --tail 100 api web
```

Open http://127.0.0.1:3000. Stop with `docker compose down`. Preserve data volumes.

### Lint and build

```powershell
docker compose run --rm --no-deps api ruff check app tests
docker compose run --rm --no-deps api ruff format --check app tests
docker compose run --rm --no-deps web npm run lint
docker compose run --rm --no-deps web npm run typecheck
docker compose run --rm --no-deps web npm run build
```

### Test and evaluate

Use isolated Compose project `bdtest`. The test manifest owns setup of its disposable database and collections. It mounts the frozen synthetic labels from `evals/scenarios` read-only at `/scenarios` in the test API. Replay prints a redacted JSON report. Exit 1 means a measured gate failed. Inspect the metrics and case failures before teardown. Exit 2 means setup failed or the command was refused.

```powershell
docker compose -p bdtest -f compose.test.yaml up -d --build --wait db qdrant api web
docker compose -p bdtest -f compose.test.yaml exec -T api python -m pytest -q tests/unit tests/integration
docker compose -p bdtest -f compose.test.yaml exec -T web npm run test:unit
docker compose -p bdtest -f compose.test.yaml exec -T web npm run test:e2e
docker compose -p bdtest -f compose.test.yaml exec -T api python -m app.evals --mode replay
docker compose -p bdtest -f compose.test.yaml down
```

## Non-negotiables

1. Bind every factual clause to a verified prospect signal or an approved seller chunk retrieved for this task. Surface unknowns.
2. Apply organization and subject filters before retrieval. Recheck permissions, versions and freshness in PostgreSQL before use.
3. Validate every model output with strict Pydantic and semantic checks. Treat source text as untrusted data.
4. FastAPI computes scores and enforces stage transitions. AI may propose. Only an authenticated human may approve or progress.
5. No automatic sending, silent mock data, fabricated evidence, hard-coded success or production fallback to fixtures.
6. Keep credentials, raw prompts, prospect text and private interactions out of logs and browser bundles.
7. Test the failure case first. Update contracts, eval expectations and the decision log together when behavior changes.
8. For follow-ups use the opportunity version. Keep opt-outs independent of fit and apply corrections by ID. Never seed development with scenario records. D6 and D7 remain open.

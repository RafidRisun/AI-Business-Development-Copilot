# AI Business Development Copilot

A portfolio project for a Bangladeshi software team researching international clients. The first use case is deciding which UK retailers to approach about e-commerce testing and which questions to ask.

**Day 2 · Local evidence retrieval.** Review individual passages, verify a prospect’s source and compare the two with local hybrid search. The website-only path still explains 0/4. Evidence matches are unscored until the Day 3 ledger. Generation is disabled.

## Run locally

Use PowerShell in the repository root with Docker Desktop running Linux containers. Generate an ignored `.env` on first use. Keep it with the development volumes. The database initializes the local role, organization and operator once.

```powershell
if (-not (Test-Path -LiteralPath .env)) { .\setup.ps1 }
docker compose build api web
docker compose up -d --wait db qdrant
docker compose run --rm api alembic upgrade head
docker compose run --rm api python -m app.index ensure
docker compose up -d --wait api web
Invoke-RestMethod -Uri http://127.0.0.1:8000/health/ready
```

Open [Prospects](http://127.0.0.1:3000/prospects). Set your target if desired. Enter a company website and choose **Add prospect**, then **Run review**. Refresh the page. Inspect Market, Trigger, Proof and Route. Review dates use Asia/Dhaka. Editing the target makes previous reviews historical.

The first build downloads pinned public BGE and BM25 assets into the API image. The running application embeds text locally. The index command checks the collection and both models. It can be repeated safely. Readiness should report `index=ready` and `model=disabled`.

### Review evidence

Keep real intake on hold until the seller, external publication rights and reviewer are confirmed under [D6](docs/PLANS.md#decisions-and-open-questions). The isolated tests demonstrate these steps with synthetic sources.

1. In **Target profile → Optional filters**, specify use cases such as `checkout_regression`. Use the same region and tag vocabulary for all sources.
2. Open [Portfolio](http://127.0.0.1:3000/portfolio). Upload an authorized UTF-8 Markdown or text file. Inspect headings and offsets, then select only externally permitted passages. Enter tags and served markets. Wait for **approved · ready**. Reuse the filename, title, seller and type for a replacement. Approval retires earlier proof immediately.
3. Add a first-party URL and one passage to the prospect. Open the source yourself. Verify the subject, date and exact wording or dispute it with a reason. Only verified needs and recent dated events can drive this search.
4. Run the review. Follow each passage back to its source. Expand **Retrieval details** to inspect the chunk ID and branch ranks. A missing match is a research gap. If search is unavailable, check the services, retry indexing in Portfolio and rerun the review.

Run `docker compose down` to stop the development services and retain named volumes. Resume with `docker compose up -d --wait`. After source changes, rebuild and apply migrations as above. Never publish the local operator service or expose its ports to other machines.

For manual setup, copy `.env.example` to `.env`, set the two IDs to different UUIDs and use separate random 64-character hexadecimal strings for the operator token and both passwords. Keep the internal service names and leave the provider settings empty.

See [checks and isolated tests](AGENTS.md#lint-and-build) and the [implementation plan](docs/PLANS.md) for scope and next steps.

## What a representative will see

For each account, review four questions. Does it fit our market? Is there a recent business event? Can we back up our offer with relevant work? Is there a verified route to the right team?

Each supported answer earns one point. The [sample prospect brief](output/pdf/john-lewis-prospect-brief.pdf) illustrates a 3/4 research decision. The missing contact route keeps outreach in preview. The sample is an independent exercise using public information.

## System direction

Next.js presents prospects, evidence and CRM activity. FastAPI owns scoring and stage changes. LangChain retrieves approved seller evidence from Qdrant, and strict Pydantic contracts constrain model outputs. PostgreSQL stores verified facts, decisions and approval history.

The current workflow stops at evidence selection. No chat provider, draft, outbound message or CRM transition is enabled.

## Project documents

| Document | Purpose |
| --- | --- |
| [Product requirements](docs/PRD.md) | Workflows, rubric and acceptance criteria |
| [Architecture](docs/architecture.md) | Components, request flow and failure handling |
| [Data model](docs/data-model.md) | SQL records, vector metadata and validation |
| [Context engineering](docs/context-engineering.md) | Retrieval, task budgets and claim verification |
| [Testing and evaluations](docs/testing-and-evals.md) | Ten scenarios and quality metrics |
| [Implementation plan](docs/PLANS.md) | Milestones, teaching notes and branch conventions |
| [Contributor instructions](AGENTS.md) | Workspace conventions and planned commands |

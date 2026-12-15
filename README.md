# AI Business Development Copilot

A portfolio project for a Bangladeshi software team researching international clients. The first use case is deciding which UK retailers to approach about e-commerce testing and which questions to ask.

**Day 1 · Local prospect review.** Save a target and a prospect, then see why a website alone earns 0/4. The review recommends parking the account without creating an opportunity or draft. No live model or seller data is needed.

## Run locally

Use PowerShell in the repository root with Docker Desktop running Linux containers. Generate an ignored `.env` on first use. Keep it with the development volumes. The database initializes the local role, organization and operator once.

```powershell
if (-not (Test-Path -LiteralPath .env)) { .\setup.ps1 }
docker compose build api web
docker compose up -d --wait db qdrant
docker compose run --rm api alembic upgrade head
docker compose up -d --wait api web
Invoke-RestMethod -Uri http://127.0.0.1:8000/health/ready
```

Open [Prospects](http://127.0.0.1:3000/prospects). Set your target if desired. Enter a company website and choose **Add prospect**, then **Run review**. Refresh the page. Inspect Market, Trigger, Proof and Route. Review dates use Asia/Dhaka. Editing the target makes previous reviews historical.

Run `docker compose down` to stop the development services and retain named volumes. Resume with `docker compose up -d --wait`. After source changes, rebuild and apply migrations as above. Never publish the local operator service or expose its ports to other machines.

For manual setup, copy `.env.example` to `.env`, set the two IDs to different UUIDs and use separate random 64-character hexadecimal strings for the operator token and both passwords. Keep the internal service names and leave the provider settings empty.

See [checks and isolated tests](AGENTS.md#lint-and-build) and the [implementation plan](docs/PLANS.md) for scope and next steps.

## What a representative will see

For each account, review four questions. Does it fit our market? Is there a recent business event? Can we back up our offer with relevant work? Is there a verified route to the right team?

Each supported answer earns one point. The [sample prospect brief](output/pdf/john-lewis-prospect-brief.pdf) illustrates a 3/4 research decision. The missing contact route keeps outreach in preview. The sample is an independent exercise using public information.

## Planned system

Next.js presents prospects, evidence and CRM activity. FastAPI owns scoring and stage changes. LangChain retrieves approved seller evidence from Qdrant, and strict Pydantic contracts constrain model outputs. PostgreSQL stores verified facts, decisions and approval history.

The first milestone saves a prospect and shows exactly why an unverified URL earns 0/4. No model credentials are needed for that path.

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

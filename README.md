# AI Business Development Copilot

A portfolio project for a Bangladeshi software team researching international clients. The first use case is deciding which UK retailers to approach about e-commerce testing and which questions to ask.

**Day 4 · Grounded outreach.** Rank prospects, inspect the sources behind each point and review a short email with three discovery questions. FastAPI composes reviewed English templates using the evidence retrieved by LangChain and Qdrant. Live generation stays disabled. Follow the [G01 research walkthrough](docs/day-3-walkthrough.md) and [Day 4 review exercise](docs/day-4-walkthrough.md).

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

### Read a scorecard

A verified company profile must match both region and industry. Verify a dated announcement with a target use case and an official team or supplier page with a path, responsible function and matching buyer role. Reviewers must confirm that the words support these labels. Only verified first-party passages can earn points. A stated need can support proof independently of a dated trigger.

Run the review, open the source links under supported factors and inspect **Evidence matches**. Read the gap and next step for any withheld point. Compare a review with the same account after revocation. A historical report needs a fresh review. Use **Ranked shortlist** to filter current reviews by market, industry, minimum fit and event age. Clear those filters to browse unreviewed and historical accounts by review status. Up to three current, undisputed accounts with at least two points are ranked.

### Review outreach

Use the [isolated test commands](AGENTS.md#test-and-evaluate) for a synthetic demonstration. The private test stack never seeds the development site. Upgrade an existing development database to `003_outreach` before starting the updated API.

1. In **Initial outreach**, confirm the target buyer role and choose direct or consultative wording. To change roles, edit the target and rerun the review.
2. Check the subject, body and three separate questions. Follow the links in **Evidence map** to verify the passages and their offsets. Check the route under **Fit breakdown**.
3. Only a current 4/4 allows **Approve revision** after checking the confirmation box. **Revise wording** creates a new unapproved revision. Editing source facts requires verification and a new account review.

An internal preview needs a verified market, a current event and approved proof for that event. A missing route blocks approval. Missing proof blocks even a preview. Revoked or expired support hides old copy. There is no sending action.

Run `docker compose down` to stop the development services and retain named volumes. Resume with `docker compose up -d --wait`. After source changes, rebuild and apply migrations as above. Never publish the local operator service or expose its ports to other machines.

For manual setup, copy `.env.example` to `.env`, set the two IDs to different UUIDs and use separate random 64-character hexadecimal strings for the operator token and both passwords. Keep the internal service names and leave the provider settings empty.

See [checks and isolated tests](AGENTS.md#lint-and-build) and the [implementation plan](docs/PLANS.md) for scope and next steps.

## What a representative will see

For each account, review four questions. Does it fit our market? Is there a recent business event? Can we back up our offer with relevant work? Is there a verified route to the right team?

Each supported answer earns one point. The [sample prospect brief](output/pdf/john-lewis-prospect-brief.pdf) illustrates a 3/4 research decision. The missing route calls for more research. The sample is an independent exercise using public information.

## System direction

Next.js presents prospects, evidence and draft reviews. FastAPI owns scoring and approval. LangChain retrieves approved seller evidence from Qdrant, and strict Pydantic contracts constrain model outputs. PostgreSQL stores verified facts, decisions and approval history.

The current workflow stops at human approval. Chat providers, outbound delivery and CRM transitions remain disabled.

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

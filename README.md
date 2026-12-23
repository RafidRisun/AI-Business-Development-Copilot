# AI Business Development Copilot

A portfolio project for a Bangladeshi software team researching international clients. The first use case is deciding which UK retailers to approach about e-commerce testing and which questions to ask.

**Day 7 · Offline demonstration.** For an independent comparison, open the local [paired review](evals/paired-review.html) before seeing the results. Otherwise watch the [90-second walkthrough](evals/results/day7.webm) and read the [measured results and limitations](docs/day-7-walkthrough.md). Ten fictional retailers use a separate sample from the [retrieval benchmark](docs/day-6-walkthrough.md). Dense recall remains below target. Live generation and sending remain disabled.

## Portfolio on Vercel

For a public demo, use the branch containing [vercel.json](vercel.json) with Root Directory `./` and Framework Preset **Other**. The Day 7 branch is `test/day-6-7-evaluations`. If Vercel defaults to a different branch, check [Production branch tracking](https://vercel.com/docs/git#customizing-the-production-branch) before sharing a URL. Keep all local credentials out of Vercel.

The build skips dependency installation and runs `node apps/portfolio/build.mjs`. Open `dist/vercel/index.html` to preview the result locally. Only that page is served. It embeds the recorded synthetic reviews and captioned video. The Next.js operator interface in `apps/web` still requires the private Docker network. The demo reveals the shortlist, so independent reviewers should complete the manual pass first.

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

Open [Discover](http://127.0.0.1:3000/discover). If this is your first visit, choose **Set target profile** and describe what you want to sell and where. Save it on [Prospects](http://127.0.0.1:3000/prospects), then return to Discover. You can also start with an approved service in Portfolio.

The first build downloads pinned public BGE and BM25 assets into the API image. The running application embeds text locally. The index command checks the collection and both models. It can be repeated safely. Readiness should report `index=ready` and `model=disabled`.

### Discover work

Discover searches automatically when you open the local page. No company website is required. The [first search walkthrough](docs/discover-walkthrough.md) explains each field and includes a Markdown template for a service.

- **Remote jobs** shows vacancies from [Himalayas](https://himalayas.app/docs/remote-jobs-api). Open the original job to check applicant location and eligibility.
- **Freelance projects** shows public fixed-price and hourly [Freelancer](https://developers.freelancer.com/) projects and contract roles from Himalayas. Check the deadline, budget and scope at the source.
- **Potential clients** finds companies from the [YC-OSS directory](https://github.com/yc-oss/api) and buyers on [UK Find a Tender](https://www.gov.uk/government/publications/open-contracting). A directory match indicates a company to research. It gives no evidence that the company intends to buy.

Each result lists shared words from your profile or an approved portfolio paragraph. Select a portfolio match to inspect the paragraph. The target region narrows results with known locations. Worldwide jobs and projects without a location can still appear. Choose **All regions** to broaden a search without changing your profile. Keyword filtering applies to the displayed suggestions.

Discover refreshes every 15 minutes while visible. Refresh runs matching again against current permissions and cached public feeds. Check source times in the sidebar. The service sends only broad search categories and supported country codes outside the stack. It keeps your documents and operator credentials local. See the [data sources and limits](docs/architecture.md#discover).

**Add to Prospects** saves only the selected company's website for you to research. Alternatively, enter a website manually on Prospects. **Run review** checks Market, Trigger, Proof and Route. A URL alone earns no points. Review dates use Asia/Dhaka. Editing the target makes previous reviews historical.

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

Use the [isolated test commands](AGENTS.md#test-and-evaluate) for a synthetic demonstration. The private test stack never seeds the development site. Upgrade an existing development database to `004_crm` before starting the updated API.

1. In **Initial outreach**, confirm the target buyer role and choose direct or consultative wording. To change roles, edit the target and rerun the review.
2. Check the subject, body and three separate questions. Follow the links in **Evidence map** to verify the passages and their offsets. Check the route under **Fit breakdown**.
3. Only a current 4/4 allows **Approve revision** after checking the confirmation box. **Revise wording** creates a new unapproved revision. Editing source facts requires verification and a new account review.

An internal preview needs a verified market, a current event and approved proof for that event. A missing route blocks approval. Missing proof blocks even a preview. Revoked or expired support hides old copy. There is no sending action.

### Plan the next action

1. On a prospect, expand **Track in pipeline**, enter an owner, next action and Dhaka due date, then confirm creation. Return through **Open opportunity**. A fit review alone creates no opportunity.
2. Open [Sales pipeline](http://127.0.0.1:3000/pipeline). Filter by stage, owner or due date. **Export CSV** downloads the applied view. Paused work is excluded from due counts. Zero rows are expected until you explicitly create an opportunity.
3. Use **Change stage** to confirm a permitted move with a reason. Qualification needs current 4/4 evidence. Record only actual, independently verified events. Link external contact to its approved draft. A reply agreeing to discussion or a confirmed meeting can support discovery.
4. Review **Follow-up** while contacted or in discovery. Check its interaction and seller links. Confirm approval separately. The application cannot send. A new interaction invalidates previous follow-up copy. Correct errors by selecting the earlier entry and explaining the correction.

The [Day 5 walkthrough](docs/day-5-walkthrough.md) demonstrates G02, opt-outs, deferrals and concurrency with isolated synthetic fixtures. Keep seller intake and provider calls on hold.

Run `docker compose down` to stop the development services and retain named volumes. Resume with `docker compose up -d --wait`. After source changes, rebuild and apply migrations as above. Never publish the local operator service or expose its ports to other machines.

For manual setup, copy `.env.example` to `.env`, set the two IDs to different UUIDs and use separate random 64-character hexadecimal strings for the operator token and both passwords. Keep the internal service names and leave the provider settings empty.

See [checks and isolated tests](AGENTS.md#lint-and-build) and the [implementation plan](docs/PLANS.md) for scope and next steps.

## What a representative will see

For each account, review four questions. Does it fit our market? Is there a recent business event? Can we back up our offer with relevant work? Is there a verified route to the right team?

Each supported answer earns one point. The [sample prospect brief](output/pdf/john-lewis-prospect-brief.pdf) illustrates a 3/4 research decision. The missing route calls for more research. The sample is an independent exercise using public information.

## System direction

Next.js presents prospects, evidence and draft reviews. FastAPI owns scoring and approval. LangChain retrieves approved seller evidence from Qdrant, and strict Pydantic contracts constrain model outputs. PostgreSQL stores verified facts, decisions and approval history.

Every stage change requires an authenticated operator. Follow-ups use only the current approved evidence and verified history. Sales activity updates the opportunity independently of the fit score.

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

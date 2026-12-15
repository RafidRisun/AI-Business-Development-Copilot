# AI Business Development Copilot

A portfolio project for a Bangladeshi software team researching international clients. The first use case is deciding which UK retailers to approach about e-commerce testing and which questions to ask.

**Status · Planning complete.** The [implementation plan](docs/PLANS.md) tracks the build. The application and its tests have yet to be created.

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

# TableFlow — development starter repository

**Status: planning only; no implementation or tests yet.** This kit is ready to review and place in a new repository. TableFlow is a working name for a fictional restaurant management system. One organization and one branch initially, no AI features until MVP is stable.

## Read in this order

1. [Product requirements](docs/PRODUCT.md): master client/guest/staff scope and business rules.
2. [Architecture](docs/ARCHITECTURE.md): proposed stack, domain schema, API and concurrency/payment design.
3. [UI design](docs/DESIGN.md): routes, layouts, states and component expectations.
4. [Implementation plan](docs/PLAN.md): sequential milestones with exit criteria.
5. [Acceptance tests](docs/ACCEPTANCE.md): invariants and reproducible test scenarios.
6. [AGENTS.md](AGENTS.md): durable coding-agent rules. [CLAUDE.md](CLAUDE.md) points Claude Code to the same rules.
7. [Beginner guide](docs/AI_ASSISTED_CODING_GUIDE.md): how to start and stay in control.
8. [STATUS.md](STATUS.md): current actual progress.
9. [Optional skill example](docs/optional-skill/reservation-review/SKILL.md): a reusable review procedure; do not install unless needed.

## Start only after reviewing the plan

Extract files into the root of a new project directory (not your existing RAG repository). Initialize Git and commit these documents. Open the project root in Codex or Claude Code, then use the first prompt in the beginner guide. Ask for planning only until you approve the design. Start milestone M1 only; do not generate the entire application.

The stack suggestion is Next.js, TypeScript, FastAPI, PostgreSQL, SQLAlchemy, Alembic, Docker Compose, Pytest and Playwright. No application code, dependency pins, service accounts or credentials are provided. The coding agent will scaffold them when explicitly asked, after checking current versions and documenting exact commands. No production secrets, live payments, deployment, or external communications are authorized by this starter kit.

Owner decisions in docs/PRODUCT.md section 19 should be reviewed before coding and changed consistently if needed. Treat all business values as fictional configurable defaults.

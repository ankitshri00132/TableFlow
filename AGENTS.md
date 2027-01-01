# TableFlow repository instructions

## Product boundaries

- Build one fictional restaurant brand, one active branch, and two connected interfaces: public diner-facing site and authorized staff operations.
- AI, multi-branch UI, SaaS signup/billing, delivery marketplace, advanced inventory, and hardware integrations are out of MVP scope. Do not add them unless the owner explicitly changes the plan.
- Do not declare a working feature unless actual implementation and verification exist.

## Where to find context

- docs/PRODUCT.md is the product requirements and business policy source, especially sections 4–13 and 19.
- docs/ARCHITECTURE.md defines proposed data model, state transitions, contracts, transactions and security.
- docs/DESIGN.md describes user-facing screens and components.
- docs/PLAN.md lists milestones, dependencies and gates.
- docs/ACCEPTANCE.md specifies testable behaviors and invariants.
- STATUS.md records actual progress and remaining blockers. Update it only with verified actions/results.
- If documents conflict, identify the conflict before making a material product change. Do not invent policies, fees, scope or tax treatment.

## Working process

### Milestone documentation and branches

- Before each milestone, create a proposal in `docs/decisions/` and stop for explicit owner review/approval.
- Retain the reviewed proposal unchanged as the historical planning record. Never overwrite it with implementation results.
- After approval, implement on a separate feature branch and maintain a corresponding `-implemented.md` document recording approved decisions/amendments, actual changes, migrations/contracts, verification evidence, failures and limitations. Mark pending work honestly.
- Keep STATUS.md and other living documentation current. Approval, implementation, owner review and merge are separate steps; commits, pushes, PRs, merges and deployment require separate owner authorization.
- M2 owner amendment: booking policy configuration is entirely deferred to M3. Deposit/cutoff/duration/buffer/hold/grace values below describe future proposals, not approved M2 settings. No policy tables, endpoints, UI, seed or acceptance tests in M2.

1. Inspect existing files, Git status and current milestone before editing.
2. For a new milestone, explain in plain language what will change, rationale, affected files, schema/API contracts and tests. Wait for owner approval before broad changes or new milestones if requested. For an authorized implementation slice, proceed with that slice only.
3. Use small, understandable changes; prefer a modular monolith, explicit services and transaction boundaries, maintained dependencies. Pin versions and lockfiles.
4. Never silently widen scope, rewrite unrelated files, overwrite user edits, delete data or weaken tests/security to make a test pass.
5. Run applicable lint/type checks, unit and real PostgreSQL integration tests, frontend build, and browser smoke for changed workflows. Record commands and real results, including failures or checks you couldn't run. Do not claim success on tool output alone.
6. Review diff for cross-branch access, race conditions, duplicate side effects, broken migrations, secret leakage and inconsistent state transitions. Update documents and STATUS.md as needed. Owner reviews before commit/push/deployment; do not do external actions or spend money without explicit authorization.

## Domain invariants

- The database/backend is authoritative for rates, capacity, booking policy, access, and financial totals. Client availability and displayed amounts are advisory.
- Scope business records by organization and branch. Even MVP with one branch must exercise scoped access checks in tests. Use tenant-aware references/constraints where relevant. No public unauthenticated internal staff API.
- Table allocations are half-open [start,end) intervals including reset buffer. Prevent overlap atomically with real PostgreSQL constraints/consistent locking. Validate guest capacity, opening hours and active holds. Expire holds explicitly; don't revive expired/cancelled reservations after a late capture. Preserve future reservations when table is physically reset.
- Separate booking, allocation, dining session, order, bill, payment and refund states. Enforce allowed transitions and permissions server-side.
- Finalized money and order snapshots are immutable; corrections add auditable linked reversal/credit records.
- Store money in integer paise and dates/timestamps explicitly; use server UTC clock and branch timezone. Future reservations must preserve approved deposit/refund rules at booking time. M2 contains no booking-policy configuration; deposit, cutoff, duration, buffer, hold and grace values require separate future owner approval.
- Deposit is not sales revenue; apply only an eligible verified, unrefunded deposit once. Refund/credit cannot exceed available captured amount. Bill status derived from verified allocations. Split payments must reconcile.
- Payment runs fake mode first, then sandbox Razorpay only; refuse live keys/actions. Never store card/CVV/bank credentials. Verify signature against raw request, provider account/order/payment identity, capture status, currency and amount. Separate dedupe of event IDs and actual captures/refunds. Durable processing before acknowledging; reconcile uncertain/late captures/refunds. No network calls inside database locks.
- Read-only analytics are computed deterministically; no AI integration until a later approved milestone.

## Security and engineering defaults

Use secure maintained session/auth patterns (cookie/CSRF or equivalent), backend RBAC, parameterized queries, token expiry and revocation, rate limiting, minimal guest data, safe logging, secrets outside Git and environment-specific config. Use transactions, migrations with rollback/forward-fix plans, unique idempotency keys scoped to actors/action, constraints to enforce invariants and manual exceptions with reasons. Never use real data for fixtures. Any destructive DB operation, real merchant setup, third-party integrations, remote changes or deploys require owner authorization.

## Test commands

M1/M2 use uv 0.14.0 / Python 3.14.11 and npm 11.21.3 / Node 26.15.1. Run from the repository root. On Windows use npm.cmd; on macOS/Linux use npm. Setup and environment instructions are in README.md.

```text
uv sync --project backend --frozen
uv run --frozen --project backend ruff check backend scripts
uv run --frozen --project backend ruff format --check backend scripts
uv run --frozen --project backend mypy --config-file backend/pyproject.toml backend/app
uv run --frozen --project backend pytest backend/tests/unit
docker compose --profile test up -d --wait db-test
uv run --frozen --project backend pytest backend/tests/integration
npm.cmd --prefix frontend ci --strict-peer-deps
npm.cmd --prefix frontend run lint
npm.cmd --prefix frontend run typecheck
npm.cmd --prefix frontend run test:unit
npm.cmd --prefix frontend run build
npm.cmd --prefix frontend exec -- playwright install chromium
npm.cmd --prefix frontend run test:e2e
uv run --frozen --project backend alembic -c backend/alembic.ini upgrade head
uv run --frozen --project backend alembic -c backend/alembic.ini check
```

Integration/browser tests require a distinct localhost tableflow_test database and use generated schemas; never substitute SQLite or weaken scope guards. The initial migration and rollback/reapplication are exercised against fresh disposable schemas. Normal shutdown preserves volumes. Do not invent passing results or run an unreviewed migration on a live database. CI is configured locally; remote runs, commits, pushes and deployment still require owner authorization.

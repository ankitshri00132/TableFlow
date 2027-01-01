# M1 foundation proposal

Status: **M0 baseline/M1 scope approved on 2026-12-31. Owner manually verified and accepted M1 on 2027-01-01, authorizing final review, commit, non-force push and CI verification. Evidence is recorded in STATUS.md.**

Prepared: 2026-12-31.

The owner authorized M1 implementation, dependency verification and local testing, then accepted the milestone and authorized its reviewed commit, normal push and CI verification. Juniper Table, Asia/Kolkata, the cream/forest UI and eight-hour server-side sessions are approved. Future business policies remain proposals. Deployment, live integration and later milestones remain unauthorized. Original planning commands below remain historical proposals until verified; use README.md for current supported commands.

## 1. Project and current state

TableFlow connects a fictional restaurant's public website with its authorized staff operations. The eventual MVP covers reservations, fake/sandbox deposits and refunds, seating, kitchen orders, billing, receipts and deterministic reports for one brand and one active branch.

The backend and PostgreSQL are authoritative for permissions, capacity, policies, state transitions and financial totals. AI, multi-branch interfaces, SaaS billing, delivery marketplaces, advanced inventory and hardware integrations remain outside MVP scope.

At the time of the original proposal, the repository was planning-only and M0 was not yet approved. The owner has since approved the baseline and M1 scope. Current implementation/results are in STATUS.md. The existing staged deletion of CLAUDE.md is an owner change and must be preserved.

Sources: [AGENTS.md](../../AGENTS.md), [PRODUCT.md](../PRODUCT.md), [ARCHITECTURE.md](../ARCHITECTURE.md), [DESIGN.md](../DESIGN.md), [PLAN.md](../PLAN.md), [ACCEPTANCE.md](../ACCEPTANCE.md) and [STATUS.md](../../STATUS.md).

## 2. M1 outcome and boundaries

M1 establishes a runnable, testable foundation. Its demo is:

1. Open a minimal fictional restaurant page that calls the real API.
2. Sign in as fictional staff.
3. View a protected staff page showing identity and authorized scope.
4. Demonstrate a backend-enforced role restriction and branch isolation.
5. Sign out and demonstrate that the old session no longer works.

M1 includes local development configuration, minimal identity/scope persistence, migrations, health/readiness endpoints, test fixtures, CI configuration and setup documentation.

It does not implement menu management, booking policies, reservations, holds, payment adapters, dining sessions, kitchen orders, bills, reports, staff administration or background jobs. Prototype screens must clearly describe their limited behavior and must not imply that these features work.

## 3. Architecture

```text
Browser
   |
   v
Next.js: public page and staff interface
   | same-origin /api requests forwarded to FastAPI
   v
FastAPI: validation, authentication, authorization and services
   |
   v
PostgreSQL: durable records and database constraints
```

Use one Next.js/TypeScript application and one modular FastAPI backend. This follows the existing architecture proposal and keeps related operations in one transaction-capable application.

Routes validate input, authorize requests and map responses/errors. Services own transaction boundaries. Data-access functions perform scoped queries using the supplied database session. Use synchronous SQLAlchemy/Psycopg access through ordinary FastAPI handlers initially, making transaction boundaries explicit and easier to inspect.

The browser uses one origin through Next.js API forwarding. FastAPI makes all authorization decisions. Frontend redirects and role-specific navigation are conveniences, not access controls. Private responses must not enter shared caches.

M1 needs no Redis, message broker, worker or payment provider. Later modules will be introduced only in their authorized milestones.

## 4. Proposed files and folders

```text
TableFlow/
  AGENTS.md
  README.md
  STATUS.md
  docs/
    decisions/m1-foundation.md
    ...existing documents
  frontend/
    app/
      (public)/page.tsx                 # /
      (staff)/staff/login/page.tsx      # /staff/login
      (staff)/staff/page.tsx            # /staff
    components/
    lib/                               # API client and shared UI helpers
    tests/e2e/
    package.json
    package-lock.json
    next.config.ts
    playwright.config.ts
  backend/
    app/
      main.py
      core/                            # settings, DB, errors, security
      modules/
        identity/                      # accounts, sessions, permissions
        organization/                  # minimal organization/branch scope
      cli.py                           # explicit local fixture provisioning
    migrations/versions/
    tests/unit/
    tests/integration/
    pyproject.toml
    uv.lock
    alembic.ini
  scripts/                             # repeatable local verification
  compose.yaml
  .env.example
  .gitignore
  .github/workflows/ci.yml
```

Create only folders with an M1 responsibility. Do not scaffold every future domain.

During authorized implementation, update README.md and AGENTS.md with exact supported commands, record approved contracts in ARCHITECTURE.md where needed, and update STATUS.md with actual evidence. Preserve unrelated owner edits and the staged CLAUDE.md deletion.

## 5. Dependency proposal and pinning

The candidate table below preserves the original proposal. Final verified selections, compatibility corrections and security checks are recorded in [m1-dependencies.md](m1-dependencies.md); that file supersedes these candidates. Current supported commands are in README.md.

These candidates were proposed during planning after reviewing release information. They have not been installed, resolved together or compatibility-tested. They are not a finalized dependency manifest. Recheck availability, security updates, peer requirements and Windows support before generating lockfiles; surface material changes for review.

| Component | Proposed candidate | Rationale |
| --- | --- | --- |
| Node.js | 26.15.1 LTS | LTS runtime; identical patch locally and in CI |
| Next.js and eslint-config-next | 16.5.2 | Matched framework/config versions; December security update |
| React and React DOM | 19.3.1 | Matching stable packages, subject to Next.js peer requirements |
| TypeScript | 6.0 release line; exact patch unresolved | Conservative compiler baseline, pending tooling compatibility |
| Python | 3.14.11 | Maintained bugfix release with ecosystem maturity |
| FastAPI | 0.170.8 | Typed API contracts and generated OpenAPI |
| SQLAlchemy | 2.1.10 | Explicit transactions and parameterized database access |
| Alembic | 1.20.1 | Versioned database changes |
| PostgreSQL | 18.7 | Supported release with range/constraint capabilities needed later |
| Playwright | 1.66.1 | Real browser smoke tests |

Supporting dependencies: Pydantic 2, Psycopg 3, pwdlib[argon2], Uvicorn, pydantic-settings, HTTPX, Pytest, Ruff and mypy. Their exact patches, compatible ESLint/type declarations and package-manager versions remain open until resolution. Do not represent these unresolved pins as approved or verified.

Use npm for the frontend and uv for Python. Commit package-lock.json and uv.lock. Pin direct dependencies, runtime and package-manager versions, the PostgreSQL image digest and CI action commit SHAs. CI installs must not rewrite lockfiles. Avoid prereleases and floating latest tags in the finished setup.

Release references used in planning:

- [Node.js downloads](https://nodejs.org/en/download)
- [Next.js December security release](https://nextjs.org/blog/december-2026-security-release)
- [React versions](https://react.dev/versions)
- [TypeScript 6.0 announcement](https://devblogs.microsoft.com/typescript/announcing-typescript-6-0/)
- [Python releases](https://www.python.org/downloads/)
- [FastAPI](https://pypi.org/project/fastapi/)
- [SQLAlchemy](https://pypi.org/project/SQLAlchemy/)
- [Alembic](https://pypi.org/project/alembic/)
- [PostgreSQL support policy](https://www.postgresql.org/support/versioning/)
- [Playwright package](https://www.npmjs.com/package/@playwright/test)
- [pwdlib](https://pypi.org/project/pwdlib/)

## 6. Authentication and authorization

Use local staff accounts and opaque server-side sessions. Use maintained password-hashing primitives rather than implementing password hashing or cryptographic primitives ourselves.

- Hash passwords with Argon2 through pwdlib. Never store plaintext passwords.
- Send a random session cookie and store only its hash in PostgreSQL.
- Use HttpOnly and SameSite=Lax cookies, with Secure required under HTTPS. Allow HTTP cookies only in explicit localhost development/test configuration.
- Rotate the session on login, enforce expiry, and support immediate revocation/logout.
- Require CSRF protection and origin validation for unsafe browser requests, including login.
- Return generic login failures and apply persistent login throttling.
- Check active user, active membership, role and branch grants on each protected request. Revoked access must not remain valid because of cached session claims.
- Exclude passwords, raw session/CSRF tokens and unnecessary identity data from logs.

Approved prototype session policy: eight-hour absolute lifetime, configurable by environment.

Provision fictional accounts through an explicit development-only CLI with private password entry. Do not publish a hardcoded demo password. Automated tests use isolated synthetic credentials. No public signup, reset email, account invitation or staff-administration interface in M1.

The role prototype demonstrates owner and kitchen login. Both can view their own staff identity; only owner can use the scoped access-check endpoint. This does not implement reports or settings permissions in advance.

## 7. Database and initial migration

Compose runs separate development and test PostgreSQL services, bound to localhost, with separate credentials and volumes. API and frontend processes run on the host for straightforward debugging. Database health checks gate startup. Use separate environment configuration for development and tests; do not connect to staging/live databases.

The first Alembic migration creates only:

- organizations and branches;
- users, memberships and membership branch grants;
- staff_sessions with token hashes, expiry and revocation;
- minimal persistent authentication-throttle records.

Use UUID identifiers, timezone-aware UTC timestamps, unique normalized account identifiers, explicit role/status checks and tenant-aware references. Composite foreign keys or equivalent database constraints must prevent granting an organization's membership to another organization's branch. Parameterize database queries.

Seed one fictional organization and branch solely to exercise identity scope. M2 adds actual restaurant configuration, tables, policies and menu data. Additional organizations/branches exist only in security test fixtures, not customer-facing UI.

Migrations are reviewed schema history. The app does not automatically create tables. CI migrates an empty test database and checks that the ORM metadata does not require an uncommitted migration. Test downgrade/reapplication only in a disposable database. Document rollback limitations; use reviewed forward fixes for existing-data corrections. No destructive development reset is a normal startup step.

Later domain migrations will use integer paise, explicit currency and UTC timestamps, with branch timezone for policy. M1 does not create financial or booking records.

## 8. API contracts

| Endpoint | Intended behavior |
| --- | --- |
| GET /health/live | Process is running; no database dependency |
| GET /health/ready | Database reachable and migration revision current; otherwise 503 |
| GET /api/v1/public/info | Minimal fictional brand information; no staff data |
| GET /api/v1/auth/csrf | Establish CSRF protection |
| POST /api/v1/auth/login | Validate credentials and create session |
| POST /api/v1/auth/logout | Revoke session and clear cookie |
| GET /api/v1/me | Minimal authenticated identity and permitted scope |
| GET /api/v1/branches/{id}/access-check | Owner-only scoped foundation check |

Use OpenAPI request/response schemas. Standard application errors have the shape `{code, message, correlation_id, field_errors?}`. Return 401 for unauthenticated access, 403 for a forbidden action within accessible scope, 404 for inaccessible branch IDs, 422 for invalid input and 429 for throttling. Return safe errors without stack traces or secrets.

The public page must exercise a real public API call. The staff page must exercise a real authenticated API call. Handle loading, failure and retry clearly; do not substitute mock success for a failing backend.

## 9. Local development commands

**Planned commands only. Do not execute these before implementation is authorized.** Exact commands must be validated against the completed scaffold and recorded in README.md and AGENTS.md.

Prerequisites: Git, the pinned Node.js/Python/uv versions, and Docker with Compose. Their presence and compatibility have not been checked yet.

From the repository root, copy the environment template once and fill its local configuration before startup. The template contains placeholders, not committed secrets. Backend settings explicitly load the root environment file. No database credentials or session secrets may use NEXT_PUBLIC_* variables.

```powershell
Copy-Item .env.example .env
uv sync --project backend --frozen
npm --prefix frontend ci
docker compose up -d --wait db
uv run --project backend alembic -c backend/alembic.ini upgrade head
uv run --project backend python -m app.cli seed-dev
```

The seed command prompts privately for fictional staff passwords and must be safe to rerun without silently overwriting existing passwords or data.

Run the API and frontend in separate terminals from the repository root:

```powershell
uv run --project backend uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

```powershell
npm --prefix frontend run dev
```

Open http://localhost:3000. Local API documentation is at http://127.0.0.1:8000/docs. Consistently use localhost for the browser origin so cookie and origin checks behave predictably.

Planned verification commands:

```powershell
uv run --project backend ruff check backend
uv run --project backend ruff format --check backend
uv run --project backend mypy backend/app
uv run --project backend pytest backend/tests/unit
docker compose --profile test up -d --wait db-test
uv run --project backend pytest backend/tests/integration
npm --prefix frontend run lint
npm --prefix frontend run typecheck
npm --prefix frontend run build
npm --prefix frontend exec -- playwright install chromium
npm --prefix frontend run test:e2e
```

Integration tests use an explicit test connection and refuse the development database. Browser tests start isolated application processes against the test database. Migration tests use their own disposable test database so other tests cannot interfere.

Normal shutdown preserves development data:

```powershell
docker compose stop
```

No reset/delete-volume command will be part of routine setup. Any destructive operation requires separate authorization.

## 10. CI and test coverage

Prepare a GitHub Actions workflow for pull requests and pushes. It performs locked installs, backend lint/format/type checks, unit tests, real PostgreSQL integration tests, migration checks, frontend lint/typecheck/build and Playwright smoke tests. Browser smoke should run against the built frontend. Install matching browser binaries through the pinned Playwright package.

CI uses synthetic data, a separate test database, minimal repository permissions, pinned action SHAs and no deployment secrets. Redact credentials and raw tokens from logs and failure artifacts. There is no deployment job.

Required M1 behaviors to test:

- Successful and failed login, session cookie behavior, absolute expiry and logout/revocation.
- Missing/invalid CSRF, disallowed origin and login throttling.
- Backend role denial, inactive accounts and revoked membership.
- Wrong-organization and unauthorized-branch access, including tampered request input.
- Database rejection of a cross-organization branch grant.
- Readiness failure for an unavailable or unmigrated database.
- Empty-database migration, schema consistency and disposable rollback/reapplication.
- Public page, login, protected page and logout through the real browser.
- Accessible labels, keyboard operation, safe error states and no horizontal overflow at mobile and desktop/tablet sizes.

These cover the relevant foundation portions of acceptance invariants I7/I8 and scope/security cases S02-S04. The full reservation, financial, backup/restore and dining browser matrices remain future milestone work; an M1 smoke test cannot satisfy them.

Creating the workflow file locally does not authorize a push or remote CI execution. Local verification comes first; remote CI results remain pending owner authorization. Report actual commands, exit codes, failures, skips and tool limitations. A configured workflow is not evidence of a successful workflow run.

## 11. UI direction

Proposed fictional identity: Juniper Table, one branch, timezone Asia/Kolkata. Use a warm cream/forest public page and a neutral staff page with accessible contrast, semantic HTML and system fonts. Document approved color and spacing tokens during M1.

Keep the public page minimal. It must not show working menu/reservation controls before those features exist. The protected staff page shows identity, role, scope and a clear foundation-prototype label. Verify mobile and desktop/tablet entry points in the actual browser using synthetic data.

## 12. Open decisions and document inconsistencies

| Decision | Proposed resolution | State |
| --- | --- | --- |
| M0 approval | Owner explicitly accepts product scope/baseline before implementation | Approved for M1 |
| Fictional identity | Juniper Table; one branch; Asia/Kolkata | Approved for M1 |
| Visual direction | Cream/forest public page, neutral staff page, system fonts | Approved for M1 |
| Authentication | Server-side cookie sessions, CSRF and eight-hour absolute lifetime | Approved for M1 |
| Dependency candidates | Approve direction; resolve exact supporting pins and compatibility before scaffolding | Approved for M1 |
| Local setup | Host API/frontend, Compose PostgreSQL | Approved for M1 |
| Business defaults | Review PRODUCT.md section 19; do not implement these policies in M1 | Not approved; separate review required |

Known inconsistencies to resolve before their workflows are implemented:

1. PRODUCT.md section 9 says check-in creates a dining session; the lifecycle and architecture associate session creation with seating. Recommended interpretation: check-in records arrival and seating opens the session. This does not affect M1.
2. PRODUCT.md's allocation diagram mentions a waitlist without a corresponding planned MVP requirement. Recommended interpretation: offer alternative times or host contact and defer waitlist functionality.

M1's minimal organization/branch fixture is for authentication tests, not early implementation of M2 branch configuration.

## 13. Acceptance checklist

M1 is ready for owner review only with implementation and evidence for each applicable item:

- [x] Approved scope and decisions recorded before implementation.
- [x] Clean-source setup works from documented prerequisites without hidden manual steps; literal Git clone is deferred until an owner-authorized commit.
- [x] Locked dependencies install without changing lockfiles.
- [x] Empty development/test databases migrate successfully.
- [x] Public and protected staff pages call the real API.
- [x] Login/logout, session expiry, CSRF, role and scope checks have passing evidence.
- [x] Real PostgreSQL tests verify scope constraints and migration behavior.
- [x] Backend lint/format/type/unit/integration checks and frontend lint/typecheck/build pass, or blockers are explicitly reported without claiming completion.
- [x] Mobile and desktop/tablet browser smoke tests pass.
- [x] CI configuration reproduces the supported checks; local and remote evidence are distinguished.
- [x] No secrets, real personal data, live payment configuration or public demo passwords are committed.
- [x] README.md and AGENTS.md contain exact supported commands.
- [x] STATUS.md records actual actions, commands, results, limitations and demo steps.
- [x] Diff reviewed for scope bypasses, unsafe transactions, migration issues, leaked secrets and unrelated changes.
- [x] Owner changes, including the staged CLAUDE.md deletion, remain intact.
- [x] No later milestone feature has been implemented.

## 14. Review and implementation gate

The owner explicitly authorized M1 implementation with dependency verification, small implementation/test steps, portable configuration and a stop for review. Unresolved business policies remain proposals; approval of the foundation does not finalize later business rules.

After authorization, implement only the approved foundation, verify it locally and present the diff, demo instructions and actual check results. Stop for owner review before any commit, push, deployment or next milestone. Update this proposal to distinguish approved decisions from verified implementation as evidence becomes available.

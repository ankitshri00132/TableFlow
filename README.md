# TableFlow · Juniper Table

TableFlow connects fictional Juniper Table's public restaurant site with a scoped staff workspace. M1 is accepted and its GitHub Actions run succeeded. M2 configuration on `feature/m2-restaurant-configuration` is manually accepted and final local gates passed; feature-branch commit/push/PR and CI verification are authorized. The existing local development migration/seed is complete. See the [implementation record](docs/decisions/m2-restaurant-configuration-implemented.md) for evidence and limitations; resulting commit/PR/CI outcomes are reported in the PR and final handoff. Asia/Kolkata remains the branch timezone. Merge, deployment and M3 require separate approval.

M2 scope is approved for public menu/location, restaurant profile, dining setup and weekly/dated hours, Owner/Manager permissions and transactional configuration reliability. **Entire booking-policy configuration is deferred to M3**; deposits, cutoff, duration, buffers, holds and grace remain unapproved. Reservations, payments, ordering/kitchen operations, reports, AI and multi-branch UI remain unimplemented. Original proposals stay unchanged; approved decisions and implementation evidence live in separate `-implemented.md` records and STATUS.md.

## Prerequisites

- Git; Node **26.15.1** with npm **11.21.3**; uv **0.14.0**; Python **3.14.11** (uv can download it).
- Docker with Compose and a running **Linux container** engine. Both database ports bind only to localhost.
- Internet access for the first locked install, PostgreSQL image and matching Playwright browser download.

Versions are pinned in `.node-version`, `backend/.python-version`, manifests and lockfiles. [Dependency verification](docs/decisions/m1-dependencies.md) explains compatibility choices. On Windows use **npm.cmd** if PowerShell blocks npm.ps1; do not change execution policy. On macOS/Linux replace `npm.cmd` with `npm` in the commands below.

All commands run from the repository root. There are no machine-specific project paths. The coding session's ignored `.tools` and `.local` directories are optional tooling/cache folders, not required setup conventions.

On this checkout, the coding session downloaded the pinned tools without changing system installations. To use those existing tools in a PowerShell terminal, run this session-only block first (repeat in each terminal). Other machines can install the prerequisites normally instead.

```powershell
$env:PATH = (Join-Path $PWD '.tools/node-v26.15.1-win-x64') + ';' + (Join-Path $PWD '.tools/uv-package/bin') + ';' + $env:PATH
$env:UV_PYTHON_INSTALL_DIR = Join-Path $PWD '.tools/python'
$env:UV_CACHE_DIR = Join-Path $PWD '.local/uv-cache'
$env:PLAYWRIGHT_BROWSERS_PATH = Join-Path $PWD '.local/pw-browsers'
```

## First setup

The following is for a new empty local database. On an existing M1 checkout, preserve `.env`/volumes and stop before `upgrade head`: M2's forward migration requires separate owner review/approval for that development target. Isolated integration/browser tests can run without migrating development data.

```powershell
uv sync --project backend --frozen
uv run --frozen --project backend python scripts/init_env.py
npm.cmd --prefix frontend ci --strict-peer-deps
docker compose --profile test config --quiet
docker compose --profile test up -d --wait db db-test
uv run --frozen --project backend alembic -c backend/alembic.ini upgrade head
uv run --frozen --project backend alembic -c backend/alembic.ini check
uv run --frozen --project backend python -m app.cli seed-dev
```

`init_env.py` generates random local database passwords in ignored `.env` and refuses to overwrite an existing file. Do not commit or paste that file. `seed-dev` privately prompts for owner/kitchen passwords of 12–128 characters and confirmation. The accounts are `owner@juniper.example` and `kitchen@juniper.example`; **there is no shared/default password**. Rerunning the command preserves existing credentials and grants. Provisioning is refused outside development mode.

On an already initialized checkout, preserve `.env` and skip only its one-time generation command. The coding session has already generated this checkout's `.env`; it has not chosen development staff passwords for you.

`seed-dev` still contains only organization/branch identity and Owner/Kitchen access. M2 adds two explicit development-only commands, after the new migration has been reviewed and its application to the target separately approved:

```powershell
uv run --frozen --project backend python -m app.cli seed-manager
uv run --frozen --project backend python -m app.cli seed-configuration
```

Manager provisioning prompts privately and preserves existing accounts/grants. The separately approved [exact fictional seed manifest](docs/decisions/m2-seed-manifest.md) contains six categories/28 dishes, Main Hall/Patio with 12 tables/42 seats, Noida/fictional phone display and daily lunch 12:00–16:00/dinner 18:00–23:00. Configuration seed fills missing stable identities, preserves edits/archives/credentials/grants and never creates booking policies. Do not run M2 migration/seed against an existing development database before owner approval. Tests create generated schemas in the separate test DB and do not require development migration.

Defaults: development PostgreSQL `127.0.0.1:5432/tableflow`; test PostgreSQL `127.0.0.1:5433/tableflow_test`. If ports conflict, change `POSTGRES_PORT` / `TEST_POSTGRES_PORT` and the corresponding URLs in `.env` consistently before first startup. Changing an existing volume's environment password does not change its database password; do not delete volumes to work around configuration problems.

## Run locally

In one terminal:

```powershell
uv run --frozen --project backend uvicorn app.main:app --reload --host 127.0.0.1 --port 8000 --no-proxy-headers
```

In another:

```powershell
npm.cmd --prefix frontend run dev
```

Open **http://localhost:3000**. Use localhost consistently for the browser; the backend's direct address is http://127.0.0.1:8000 and local API docs are at `/docs` there. Backend settings and Next.js explicitly read the root `.env`. `BACKEND_URL` is server-only and read at request time; no database credentials belong in `NEXT_PUBLIC_*` variables.

Demo: public page → staff sign-in → owner access check → sign out → kitchen sign-in → access denied for the same owner-only check. The kitchen account can see its own authorized identity. No real restaurant data or operations are present.

For a production **local test build**, run `npm.cmd --prefix frontend run build`, then `npm.cmd --prefix frontend run start` instead of the dev server. This does not make the prototype production-ready or authorize deployment.

Stop API/UI with Ctrl+C. Preserve database data with:

```powershell
docker compose --profile test stop
```

## Checks

```powershell
uv run --frozen --project backend ruff check backend scripts
uv run --frozen --project backend ruff format --check backend scripts
uv run --frozen --project backend mypy --config-file backend/pyproject.toml backend/app
uv run --frozen --project backend pytest backend/tests/unit
docker compose --profile test up -d --wait db-test
uv run --frozen --project backend pytest backend/tests/integration
npm.cmd --prefix frontend run lint
npm.cmd --prefix frontend run typecheck
npm.cmd --prefix frontend run test:unit
npm.cmd --prefix frontend run build
npm.cmd --prefix frontend exec -- playwright install chromium
npm.cmd --prefix frontend run test:e2e
```

Type checking generates Next route types first, so it also works before the first build. Browser tests require the production build, take ports 3001/8001, start their own servers and refuse to reuse existing servers. Playwright covers desktop (1440×1000), tablet (820×1180) and mobile (390×844) Chromium viewports; this is not a claim of native mobile or all-browser coverage.

Tests use **real PostgreSQL**. Integration tests fail rather than skip if `TEST_DATABASE_URL` is missing or does not select the separate localhost `tableflow_test` database. Each test migrates its own random schema and removes only that schema afterward. Browser tests likewise create a random test schema and synthetic credentials, then clean up that schema. They never seed or reset development data. Do not run tests against real/customer databases.

Browser login traces are disabled to keep passwords out of trace artifacts. Successful public/staff screenshots contain fictional data and appear in ignored `frontend/test-results`. The API outage/recovery browser case uses an intercepted 503 response; normal public/auth/role cases call the real local API and PostgreSQL.

Optional clean-source check:

```powershell
uv run --frozen --project backend python scripts/verify_clean.py
```

This copies non-ignored source into an ignored `.local/clean-check-*` folder, installs fresh dependencies, generates fresh credentials, starts a separate Compose project on available ports, migrates empty databases and runs all checks/browser smoke. It stops its containers and **preserves their synthetic volumes**. It needs pinned Node/uv on PATH and Playwright browsers already installed. This verifies the reviewed working tree before commit; it is a source-copy check, not a literal Git clone, and performs no commit or push.

Optional complete locked dependency audits (create `.local` first if it does not exist):

```powershell
uv export --project backend --frozen --no-hashes --no-emit-project --output-file .local/audit-requirements.txt --quiet
uv run --frozen --project backend pip-audit -r .local/audit-requirements.txt --no-deps --disable-pip --progress-spinner off
npm.cmd --prefix frontend audit
```

The audit input includes all exact transitive pins; `--no-deps` avoids resolving a different dependency tree. Installation integrity remains enforced by lockfile hashes. Audit results depend on available advisory data and are not a security guarantee.

## Important files and decisions

- `backend/app/core`: environment validation, engine/session setup, safe errors and security helpers.
- `backend/app/modules/identity`: server-side sessions, password verification, CSRF, persistent login throttling and permission checks.
- `backend/app/modules/organization`: minimum organization/branch scope model.
- `backend/migrations`: reviewed Alembic schema history. Never edit an already-applied migration; use a reviewed forward migration. Downgrade is destructive and tested only in generated disposable schemas.
- `frontend/app`: public, login and staff pages; the API forwarding route keeps browser requests on one origin and never forwards client-supplied proxy identity headers.
- `.github/workflows/ci.yml`: Linux checks with pinned action SHAs, locked installs, real PostgreSQL, browser smoke and audits. No deployment, remote execution or successful CI run is implied by this file.

Sessions expire after eight hours and rotate on login; logout revokes them in the database. HttpOnly/SameSite cookies and session-bound CSRF tokens protect browser mutations. Production configuration requires HTTPS/secure cookies, but production readiness, staff recovery/admin flows, security operations and expired-record maintenance remain future work. Login throttling uses email and direct peer-address buckets; through the local forwarding server, the address bucket is shared. Trusted client-IP infrastructure is not configured.

Default login limits are five attempts per normalized staff email and fifty per direct peer address in a 15-minute window; successful attempts count too. A fresh CSRF token does not reset those database-backed counters. Wait for the window rather than resetting database data.

Read [AGENTS.md](AGENTS.md), [product requirements](docs/PRODUCT.md), [architecture](docs/ARCHITECTURE.md), [design](docs/DESIGN.md), [plan](docs/PLAN.md), [acceptance](docs/ACCEPTANCE.md), and the [approved M1 proposal](docs/decisions/m1-foundation.md) before further changes. Owner accepted M1 on 2027-01-01 and authorized final review, commit, normal push and CI verification. Deployment, live integrations and later milestones require separate approval.

## M2 local demo after reviewed development migration

Open `/menu` and `/locations` as a guest. Search/category-filter dishes; check the unavailable Thai Green Curry, local pizza/noodle/brownie photos and plate placeholders. Location shows Asia/Kolkata hours and the nonfunctional Indian contact placeholder. No reservation/payment action is present.

Sign in as a privately provisioned Owner: use `/staff/menu` to create/edit a category/dish, save an INR price, toggle availability and archive/restore. Reload and refresh a separate guest context to confirm persisted changes. In `/staff/settings`, edit profile/contact (Owner only), areas/tables and weekly/dated hours (Owner/Manager). Two signed-in contexts editing the same saved version must show a conflict instead of overwriting; the losing form retains entered values until explicit refresh. Kitchen has no configuration editor access. Existing M1 owner-check/logout demo remains available at `/staff`.

Photo authors, source/license links and local-download details are in [CREDITS.txt](frontend/public/menu-assets/CREDITS.txt). No photo hotlinks, media uploads, external map calls or new runtime dependencies. Browser fixture credentials remain synthetic/private and traces stay disabled.

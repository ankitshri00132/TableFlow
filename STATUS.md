# Actual project status

Updated: 2027-01-01. **M1 manually verified and accepted by the owner; final pre-commit review passed.** Owner explicitly authorized the reviewed M1 commit, normal push to the existing GitHub repository and GitHub Actions verification. Deployment, live integrations and later milestones remain unauthorized. Commit/push/remote CI outcomes are pending at the time this pre-commit record is written and will be reported against the resulting commit.

- M0: Product baseline approved by owner on 2026-12-31. Future business policies still require separate approval.
- M1: Implemented and accepted by owner on 2027-01-01 after manual owner login and kitchen authorization checks. Pre-commit verification below.
- M2–M9: Not started.
- M10: Future, explicitly out of scope.

## Approved scope and resulting behavior

Juniper Table fictional identity, one branch, Asia/Kolkata, cream/forest UI and eight-hour server-side sessions. Staff accounts are provisioned locally, without public registration or default passwords.

Implemented a Next.js public page and staff login/workspace connected to FastAPI; public/liveness/readiness endpoints; cookie sessions, CSRF, persistent login throttling, backend owner/kitchen checks and explicit branch access; PostgreSQL scope constraints; reviewed initial Alembic migration; separate development/test Compose services; locked dependencies; CI configuration and setup/check documentation.

No menu configuration, reservations, payments, dining/kitchen workflows, reports, AI, SaaS or multi-branch interface was added. The staged owner deletion of CLAUDE.md remains intact and was not restored or restaged.

## Implementation sequence and evidence

1. Verified official registry metadata, peer/runtime requirements, Windows wheels, runtime download availability and initial advisory data. Downloaded pinned tools into ignored project-local folders without changing system installations. First six foundation unit tests passed on Python 3.14.11 before proceeding to authentication.
2. Reviewed/generated `0001_foundation`, applied it to the empty local development database, and checked schema consistency. Implemented scoped identity/authentication. First backend gate: 20 tests passed with real PostgreSQL, then 23 after adding secure-cookie, throttle-window and expired-CSRF coverage. Final database-separation regression coverage increased the suite to 24.
3. Implemented public/staff pages and runtime-configured API forwarding. Frontend lint, type checking and production build passed. Browser smoke passed after correcting an ambiguous test locator; screenshots were visually inspected using synthetic data.
4. Added pinned Linux CI configuration and clean-source verification. Ran a fresh source-only copy with new virtualenv/node_modules, random credentials, separate Compose project/available ports and empty PostgreSQL databases. All quality, migration, backend and browser checks passed. No source or lockfile update was needed for the relocated copy.

## Final local check results

Commands below ran from the repository root or its generated clean-source copy. Tools were selected through session-local PATH/cache environment variables; no application file contains a machine-specific project path.

| Actual command/check | Result |
| --- | --- |
| `uv sync --project backend --frozen` | Exit 0 in clean-source copy; fresh Python 3.14.11 environment |
| `npm.cmd --prefix frontend ci --strict-peer-deps` | Exit 0 in clean-source copy; 185 packages installed, 186 audited, zero known vulnerabilities |
| `python scripts/init_env.py` | Exit 0; ignored configuration generated with random local credentials |
| `docker compose --profile test config --quiet` and `up -d --wait db db-test` | Exit 0; separate healthy PostgreSQL 18.7 services |
| `backend/.venv/Scripts/python.exe -m alembic -c backend/alembic.ini upgrade head` | Exit 0 against empty development DB and fresh fixture schemas |
| `backend/.venv/Scripts/python.exe -m alembic -c backend/alembic.ini check` | Exit 0; no new upgrade operations detected |
| `uv run --frozen --project backend ruff check backend scripts` | Exit 0 |
| `uv run --frozen --project backend ruff format --check backend scripts` | Exit 0; 24 Python files formatted |
| `uv run --frozen --project backend mypy --config-file backend/pyproject.toml backend/app` | Exit 0; no issues in 16 source files |
| `backend/.venv/Scripts/python.exe -m pytest backend/tests/unit backend/tests/integration` | Exit 0; **24 passed** (7 unit, 17 real PostgreSQL integration), final run without warnings |
| `npm.cmd --prefix frontend run lint` | Exit 0; supported ESLint 10/plugin configuration |
| `npm.cmd --prefix frontend run typecheck` | Exit 0; route generation plus strict TypeScript checking, including before first clean build |
| `npm.cmd --prefix frontend run build` | Exit 0; public/login/staff pages and dynamic API forwarding route |
| `npm.cmd --prefix frontend exec -- playwright install chromium` | Exit 0; matching Chromium/headless shell installed into ignored local cache |
| `npm.cmd --prefix frontend run test:e2e` | Exit 0; **9 passed**, desktop/tablet/mobile Chromium against production build and real local API/PostgreSQL |
| `backend/.venv/Scripts/python.exe scripts/verify_clean.py` | Exit 0; repeated full setup/checks with fresh source copy, fresh DBs, **24 backend + 9 browser tests passed** |
| Final `pip-audit` against complete exported locked Python requirements | Exit 0; **68 applicable dependencies, zero known advisories** |
| Final `npm.cmd --prefix frontend audit` | Exit 0; zero known vulnerabilities |
| Compare both lockfiles with clean-source copy using `git diff --no-index` | Exit 0; unchanged |
| `git diff --check`, ignored-file verification and machine-path search | Exit 0; no whitespace errors or hardcoded project/user paths in application/config/tooling files; secrets/caches ignored |

The audit export command was `uv export --project backend --frozen --no-hashes --no-emit-project --output-file .local/audit-requirements.txt --quiet`. Audit command: `backend/.venv/Scripts/pip-audit.exe -r .local/audit-requirements.txt --no-deps --disable-pip --progress-spinner off --cache-dir .local/audit-cache --format json --output .local/python-audit.json`. All exact transitive pins were included; lockfiles retain installation hashes. pip-audit prints advisory guidance about using hashed audit input, but completed successfully. No advisory was suppressed.

Clean verification evidence remains in ignored `.local/clean-check-f3079237`. Successful screenshots are in ignored `frontend/test-results/foundation-public-API-*/public.png` and `staff.png`; desktop public, mobile public and tablet staff screenshots were visually inspected. Screenshots contain fictional data. Browser login traces are disabled.

## What the tests prove and their limits

- Real PostgreSQL checks cover organization/branch FK consistency, denied foreign/sibling branch access, role denial, active account/membership/grant/branch/organization checks, revocation/expiry, session rotation/logout, CSRF/origin binding, persistent throttling and a six-connection synchronized throttle race.
- Migration tests upgrade fresh schemas, check metadata drift, and downgrade/reapply only within generated disposable schemas. No development data was downgraded/reset.
- Browser tests cover public connectivity, protected-route redirect, keyboard form use, owner success, kitchen denial, reload persistence, logout, invalid credentials, API error/retry and no horizontal overflow at 1440×1000, 820×1180 and 390×844.
- Normal browser/auth tests call real local services. The browser outage case intercepts one API request with a synthetic 503; it is not a provider/network integration test. No payment provider was mocked or contacted because payments are outside M1.
- This is Windows-local evidence with PostgreSQL Linux containers. Linux CI is configured and reviewed but **not remotely executed**. No literal Git clone of uncommitted work was possible without committing; clean-source verification deliberately copies the reviewed non-ignored files instead.
- A final regression test verifies that browser fixtures refuse the development database even through localhost/127.0.0.1 aliases. Both fixture paths enforce distinct local test-database selection before creating schemas.
- These checks are not full accessibility, penetration, load, backup/restore, multi-browser or production-readiness certification. Expired-record cleanup/retention, staff recovery/admin UI, trusted production client-IP handling and full security audit operations remain future work.

## Failures encountered and resolutions

- Git initially refused sandbox ownership; command-local safe.directory was used for inspection. No global Git setting was changed.
- PowerShell refused npm.ps1; npm.cmd works without changing execution policy.
- Installed uv 0.11.8 could not locate Python 3.14.11. Verified project-local uv 0.14.0 was used. Initial archive/DNS/timeouts were resolved by retry; Node archive SHA-256 verified before use.
- First frontend install reported unsupported ESLint 9. Strict resolution of ESLint 10 with Next's bundled preset failed through its import plugin. Switched to verified supported direct plugins; strict peer installation, lint and audits pass. No force/legacy-peer-deps override.
- Initial mypy handler-signature errors were corrected to match the framework's Exception handler contract; no type checks were disabled.
- First browser run: 6 passed / 3 failed because the login-error locator also matched Next's route announcer. Scoped the assertion to main content; final 9 passed without weakening the assertion.
- Initial HTTPX deprecation warning was resolved with verified HTTPX2 2.18.4; final 24-test run has no warnings. Sandbox-only cache-permission warnings did not occur in the final clean-source run.
- Playwright/Next printed a harmless FORCE_COLOR/NO_COLOR environment warning. No unresolved test failure remains.

## Current local state and review instructions

Development accounts were provisioned privately by the owner, who manually confirmed login and role behavior using http://localhost:3000. Exact Origin enforcement remains enabled. No development password or password hash was inspected or included in the commit. The pre-commit checks used only generated schemas in the separate test database and preserved development data.

Use README.md's session-local tool block on this checkout if the system tools are still older, then follow setup/start instructions. Start Compose, migrate if needed, choose your local fictional staff passwords, run API/UI in separate terminals and open http://localhost:3000. Existing `.env` should be preserved; skip its one-time generation command if present.

Owner accepted M1 and explicitly authorized the commit message `feat: complete M1 foundation and staff authentication`, a non-force push to origin/main and checking GitHub Actions. Do not deploy, enable live integrations or start M2. Future business defaults in PRODUCT.md section 19 remain unapproved.

## Final pre-commit review — 2027-01-01

- Reviewed staged, unstaged and untracked files against AGENTS.md and the approved M1 boundary: backend scope checks, session/CSRF behavior, transaction ordering, database constraints/migrations, frontend forwarding and test isolation. No application-code correction was necessary. Updated stale acceptance/authorization documentation.
- Preserved the staged CLAUDE.md deletion. Reviewed the Next.js-generated frontend/AGENTS.md guidance and included it as source instructions, not a runtime/cache artifact.
- Fetched origin and verified HEAD and origin/main had zero divergence before committing. No merge, rebase or force push was performed during review.
- Re-ran `ruff check backend scripts`, `ruff format --check backend scripts`, strict mypy, frontend lint/typecheck/build: all exit 0; 24 Python files formatted and 16 backend source files type checked.
- Re-ran `backend/.venv/Scripts/python.exe -m pytest backend/tests/unit backend/tests/integration`: **24 passed**, exit 0, including real PostgreSQL migration rollback/reapplication, cross-scope constraints and the concurrent throttle test.
- Re-ran `npm.cmd --prefix frontend run test:e2e`: **9 passed**, exit 0, against the production build and real isolated API/PostgreSQL fixture. Only harmless FORCE_COLOR/NO_COLOR warnings remain.
- Refreshed npm and complete locked Python advisory checks: both exit 0, no known vulnerabilities. No findings suppressed.
- Source and Git-index checks reject .env files (except placeholder-only .env.example), dependencies, local tooling/caches, build output and test artifacts; compare private environment credentials without printing their values; scan for private-key/provider-token/password-hash literals. .env.example and both dependency lockfiles must remain tracked. Final index verification is performed immediately before commit.
- Review tools/reports are kept in ignored .local. No additional feature, deployment or live integration is included.

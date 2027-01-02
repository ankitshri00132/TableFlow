# Actual project status

## M3 accepted · feature-branch commit, push and PR authorized · 2027-01-02

The Owner accepted both corrected phone forms. The fixed `+91` is inside a unified field and exactly ten ASCII digits are accepted. Reviewed the complete M3 diff against accepted M2 merge `f6c1b5e08a81ab4ea25ca448de0e34f887fe08da` and D1–D10. The latest layout change touches CSS and browser assertions. Canonical storage, backend validation, permissions and reservation behavior remain intact.

Final frontend lint, typecheck, production build, 2 unit tests and all 30 desktop/tablet/mobile Chromium cases passed. Earlier unchanged evidence includes 74 backend tests, backend quality gates, clean-source setup, isolated migration checks and zero known dependency audit findings. All 25 development table fingerprints and `.env` matched before and after. The original proposal and migration checksums match. [Final review and screenshots](docs/decisions/m3-table-reservations-implemented.md#final-m3-pre-commit-review--2027-01-02). The Owner accepted the implementation, manual review, phone correction and final verification, and authorized the reviewed commit, normal push of `feature/m3-table-reservations` and PR targeting `main`. GitHub Actions results will be reported against the resulting commit. Merge, deployment and M4 remain separate approval gates.

## M3 manual acceptance follow-up verified · final Owner review pending · 2027-01-02

Recorded Owner-reported policy publication, web and phone bookings, cancellation, distinct allocations, closure conflict, Kitchen denial, independent Edge/Brave contention, and hold expiry and capacity reclamation. Both booking forms now use a fixed `+91` prefix and accept ten ASCII digits. Both APIs normalize newly accepted contacts to `+91` followed by the digits. All 25 development table fingerprints and the `.env` matched before and after the correction.

Fresh isolated source verification passed with 74 backend tests, 2 frontend unit tests and 30 Chromium cases. Lint, format, type checks, build, migration checks and locked dependency audits passed. The migration and original proposal checksums match. The existing running demo was left as-is. The corrected build and uncommitted changes await final Owner review on `feature/m3-table-reservations`. [Manual evidence and exact checks](docs/decisions/m3-table-reservations-implemented.md#owner-manual-acceptance-and-phone-correction--2027-01-02).

## M3 localhost demo started · Owner publication pending · 2027-01-02

Started the API, existing M3 frontend build and the periodic hold-expiry worker on `feature/m3-table-reservations` using the verified `0003_reservations` development database. API and frontend listeners and the database host binding are on `127.0.0.1`. The local demo secret was generated privately and is held in the API and worker process environments for this session. The original `.env` was preserved.

API liveness/readiness and the public menu, staff login and reservation pages returned HTTP 200. The proxied menu returned six categories and 28 dishes. The worker's initial sweep affected zero rows, and a read-only policy check returned `policy_unpublished`. All 16 M1/M2 fingerprints still match and all eight M3 tables are empty. The demo is ready for Owner publication and [manual acceptance](README.md#m3-local-reservation-demo).

## M3 development migration applied and verified · 2027-01-02

On `feature/m3-table-reservations` at accepted M2 merge `f6c1b5e08a81ab4ea25ca448de0e34f887fe08da`, applied only `0003_reservations` to `127.0.0.1:5432/tableflow`, schema `public`, after explicit owner authorization. The approved migration SQL, original proposal and verified backup checksums matched. Alembic metadata check passed. The installed extension and UUID operator class, 12 scoped foreign keys, active-only half-open GiST constraint and policy immutability trigger were confirmed. All eight new tables are empty.

All 16 existing M1/M2 domain and operational table fingerprints matched the pre-migration backup. The only expected data difference was the Alembic revision. PostgreSQL remains running on the original volume with the original `.env`. The application is stopped and policy publication is pending. [Migration commands and verification evidence](docs/decisions/m3-table-reservations-implemented.md#approved-development-migration-applied--2027-01-02).

## M3 development backup and preflight verified · migration approval pending · 2027-01-02

On `feature/m3-table-reservations`, verified accepted baseline `f6c1b5e08a81ab4ea25ca448de0e34f887fe08da` and the original proposal checksum. The regenerated forward SQL matches the reviewed SQL. PostgreSQL 18.7 at `127.0.0.1:5432/tableflow`, schema `public`, remains at `0002_configuration`. The configured local role has the required permissions and `btree_gist` 1.8 is available to install.

Backed up the development database to ignored `.local/m3-development-20270102T083038Z/tableflow-before-m3.dump` (62,350 bytes). Archive inventory, full decode and full isolated restore passed. All 17 counts and fingerprints matched the source snapshot and the post-backup development check. The development volume and `.env` were preserved. No migration, seed or policy publication was performed. [Preflight detail, backup fingerprints and exact upgrade command](docs/decisions/m3-table-reservations-implemented.md#development-pre-migration-review-and-backup--2027-01-02).

## M3 locally verified · owner review pending · 2027-01-02

Implemented the owner-approved local reservation demo on `feature/m3-table-reservations` from accepted M2 merge `f6c1b5e08a81ab4ea25ca448de0e34f887fe08da`. Local `main` was fast-forwarded without force. The original proposal's SHA-256 matches before and after implementation. [M3 implementation record](docs/decisions/m3-table-reservations-implemented.md) · [Reviewed migration SQL](docs/decisions/m3-migration-review.sql) · [Local demo](README.md#m3-local-reservation-demo).

Passed 73 backend tests with real PostgreSQL integration, 2 frontend unit tests, 30 Chromium desktop/tablet/mobile cases, Ruff lint/format, mypy, frontend lint/typecheck/build and migration metadata checks. The PostgreSQL suite verified the GiST constraint, allocation races, deadline handling and preservation of M2 data on upgrade. Application verification used isolated synthetic fixtures. Existing development data and policy were untouched. M3 remains uncommitted and is awaiting explicit review.

## M2 merged and verified · M3 proposal awaiting review · 2027-01-02

[PR #1](https://github.com/ankitshri00132/TableFlow/pull/1) merged into `main` at `f6c1b5e08a81ab4ea25ca448de0e34f887fe08da`. GitHub reports success for [TableFlow checks run 53154048241](https://github.com/ankitshri00132/TableFlow/actions/runs/53154048241) on that commit. After fetching, `origin/main` matches the accepted SHA. Local `main` is three commits behind with no local-only commits. The checked-out M2 feature branch has the same tracked tree as the accepted merge. No checkout or local branch update was performed.

The original [M3 table-reservations proposal](docs/decisions/m3-table-reservations.md) is ready for explicit owner review. M3 policy recommendations are pending. Planning involved source and baseline inspection only, with no M3 application changes, database operations or test runs.

## M2 manually accepted; final local gates passed — 2027-01-01

Owner authorized M2 with D1–D10 amendments on `feature/m2-restaurant-configuration`, based on exact accepted M1 commit `f9e72f86232fa9b5a2d6821667a373b47a444375`. Original proposal preserved byte-for-byte; separate [M2 implementation record](docs/decisions/m2-restaurant-configuration-implemented.md) contains approved scope and evolving evidence. Owner separately approved the exact 28-dish/table/photo seed manifest. Entire booking-policy configuration is deferred to M3; no deposit/cutoff/duration/buffer/hold/grace values approved.

Implemented scoped profiles, dining setup, weekly/dated schedules, menu CRUD/public projections, Manager permissions, transactional audit/replay/version checks, explicit non-overwriting seed and responsive public/staff screens with three locally licensed sample photos. **Owner manually accepted M2 and final local pre-commit gates passed; the reviewed feature-branch commit, normal push, PR and CI verification are authorized.** Commit/PR/CI outcomes are reported against the resulting commit in the PR and final handoff. No merge, branch deletion, deployment or M3 is authorized.

Final verified gates: backend **61 passed** (23 unit + 38 real PostgreSQL integration, all M1 cases retained); frontend unit **2 passed**; production Chromium browser suite **24 passed** (desktop/tablet/mobile, including all 9 M1 cases). Ruff lint/format, strict mypy (29 source files), frontend lint/typecheck/build and diff whitespace checks pass. M1 migration and both lockfiles unchanged; original proposal SHA-256 unchanged. Reviewed new migration passes disposable empty/populated-M1 upgrades, metadata checks and rollback/reapply with Manager downgrade guard. Synthetic screenshots inspected at all three sizes. Full commands/results/failures/limitations, photo licenses, [migration SQL](docs/decisions/m2-migration-review.sql), seed manifest and demo steps are in the implementation record/README.

Initial DB service/cached-browser path issues, test-module naming, a test-throttle setup error and browser selector/save-wait issues were corrected; no test/security guards weakened and no unresolved functional failure remains. At the initial M2 implementation review, development target `127.0.0.1:5432/tableflow` was unavailable and unchanged; its later authorized rollout is recorded next. Fresh dependency installation/audit, clean-source reinstall and remote CI were not rerun for M2. Node module-detection and Playwright color-environment warnings remain harmless and unsuppressed. The Historical M1 section preserves earlier evidence separately.

### Manual acceptance and final pre-commit evidence

Owner confirmed public home/menu/location, all six categories, supplied dietary labels, filters/search and daily lunch/dinner including Sunday; Owner access; Manager menu/setup/hours access with profile/Owner-check denial; Kitchen denial; stale-edit conflict; public price/availability persistence and restoration; table capacity 4→5→4; archive/restore; and 2027-01-10 closure display/deactivation with retained Inactive record. This is owner-reported manual acceptance, distinct from automated tests.

Final existing-checkout checks: Ruff lint/format (40 files), strict mypy (29 source files), **61 backend tests passed in 83.26s**, frontend lint/typecheck/build, **2 frontend unit tests**, **24 browser cases (1.2m)** all passed. Frozen locked Python audit: **68 dependencies, zero known vulnerabilities**; npm audit: **zero vulnerabilities**, both exit 0 with no suppression or dependency changes. Initial sandbox audit network access failed; elevated authorized retry succeeded.

Clean-source verification `.local/clean-check-a7b0aed2` **passed, exit 0**: fresh frozen Python/npm installs, separate new databases/Compose project, migrations/metadata, all quality checks, **61 backend + 2 frontend unit + 24 browser tests**. Synthetic containers stopped; volumes preserved. Original lockfiles unchanged. Read-only development snapshots before/after confirmed existing identity/grants/configuration/audit/replay data, inactive dated closure and `.env` unchanged. Original proposal unchanged and included in the reviewed 59-file staging list; private/generated files and actual `.env` secret values absent. No genuine M2 source issue required correction; no guards weakened. Detailed commands/results and limitations are in the separate implementation report. No required local gate remains failing or skipped.

### Initial M2 PR and scoped CI follow-up

Authorized commit `9d5d75cbd5aeeff0183e7fef7f2be2b948808fc7` was normally pushed to the feature branch; [PR #1](https://github.com/ankitshri00132/TableFlow/pull/1) targets main and remains unmerged. Original proposal bytes were verified in the commit. Initial PR CI [53150335677](https://github.com/ankitshri00132/TableFlow/actions/runs/53150335677) **passed all gates**. Initial push CI [53150265304](https://github.com/ankitshri00132/TableFlow/actions/runs/53150265304) **failed one mobile browser case** (23 passed) waiting for a table option; backend/build passed and subsequent audit/lockfile steps were skipped in that failed run.

The test did not await successful table persistence before starting the next form mutation/reload. Test-only follow-up adds explicit successful-response and persisted-option waits for sequential table/area/dish saves, retaining all assertions and timeout/retry/security settings. No application/schema/dependency change. Local lint/typecheck, **2 unit tests and 24 browser cases (1.1m) passed**, exit 0, after the complete correction; updated-head CI outcomes are reported in the PR/final handoff. Development data/`.env` and manual review history remain unchanged. No merge/deploy/M3.

### Authorized existing development rollout — 2027-01-01

After that original verification, the owner explicitly approved the reviewed forward migration and approved fictional seed on the existing local development DB only. Verified actual Alembic SQL matches the reviewed offline SQL; original proposal hash unchanged. Started the existing `db` container with `docker compose start --wait db`, preserving `.env` and `tableflow_dev-data`. Confirmed exact target `127.0.0.1:5432/tableflow`, public schema, revision `0001_foundation`, one org/branch and existing Owner/Kitchen accounts with two explicit grants.

Created and verified ignored backup `.local/m2-development-20270101T131251Z/tableflow-before-m2.dump` (16,679 bytes; SHA-256 `a83f117399d7304aaa4c0486fac804c8bae2a2378dfa10ce0a1b274f8aa25c64`). TOC includes all M1 table/data entries; full archive decode passed without executing restore SQL. Applied `upgrade 0002_configuration` and Alembic metadata check: both exit 0. All seven original identity/scope/auth tables matched pre-migration row-count/fingerprint evidence; no credentials displayed. No downgrade/reset/database or volume recreation.

Official `seed-configuration` exited 0 and exact approved fields were verified: 1 profile, 14 weekly periods, 2 areas, 12 tables/42 seats, 6 categories, 28 dishes, 50 seed audit events, no exceptions/policy records. Second invocation exited 0 with all configuration/audit rows unchanged. Owner privately completed `seed-manager`; active Manager role and explicit branch grant verified without reading/displaying the password. Original Owner/Kitchen account/grant records and `.env` remain unchanged. Metadata check passed again afterward.

Backend and existing frontend production build are running at `http://127.0.0.1:8000` / **http://localhost:3000**. Read-only development smoke: 11 page/health/photo endpoints returned 200; proxied API has approved menu/hours; unauthenticated settings API returns 401. These development operations are separate from the earlier isolated 61 + 2 + 24 test results; no fresh browser/auth suite against development or owner acceptance is claimed. Full backup/migration/provisioning evidence, exact URLs/manual steps and ignored log paths are in the separate implementation record. Stopped for owner review; no external action or M3.

## Historical M1 status and evidence

### Verified M1 remote outcome

GitHub's commit workflow API confirms accepted M1 commit `f9e72f86232fa9b5a2d6821667a373b47a444375` passed push workflow **M1 checks**, run **1**, conclusion **success**: [Actions run 53070283395](https://github.com/ankitshri00132/TableFlow/actions/runs/53070283395). This supersedes the historical pending-remote wording in the pre-commit record below.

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

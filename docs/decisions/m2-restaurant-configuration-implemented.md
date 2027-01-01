# M2 implementation record

Status: **Owner manually accepted M2 on 2027-01-01; final local pre-commit gates passed.** The owner authorized the reviewed feature-branch commit, normal feature-branch push, PR to main and CI verification. Commit/PR/CI outcomes are reported against the resulting commit in the PR and final handoff. No merge, branch deletion, deployment or M3 is authorized. Implementation and existing-development rollout evidence below is retained separately from this final review.

## Approved decisions and amendments

The owner's implementation authorization supersedes conflicting recommendations in the unchanged [original proposal](m2-restaurant-configuration.md).

| Decision | Approved outcome |
| --- | --- |
| D1 | Add Manager. Owner alone edits restaurant profile/contact. Owner and Manager manage scoped menus, areas, tables and opening hours. Kitchen keeps limited M1 access without configuration edits. No staff administration/invitations/recovery or kitchen availability permissions. |
| D2 | Existing Juniper Table branch, Asia/Kolkata, cream/forest. Fictional multi-cuisine Indian/Italian/Continental/Asian restaurant in Noida, Uttar Pradesh, India. Nonfunctional `+91 XXXXX XXXXX` placeholder. |
| D3 | Main Hall T01–T09; Patio T10–T12. Four 2-seaters, seven 4-seaters, one 6-seater: 12 tables, 42 seats. Configuration only. |
| D4 | Daily 12:00–16:00 and 18:00–23:00; dated closures/replacement hours. No breakfast/overnight. Slot/allocation closing rules deferred to M3. |
| D5 | Entire booking-policy configuration deferred to M3: no policy tables, references, versions, APIs, UI, seed or acceptance tests. All numeric booking/payment defaults remain unapproved. |
| D6 | Cancellation/no-show/rescheduling/refunds/deposit adjustment deferred to future milestones. |
| D7 | Approximately 25–30 original sample dishes in Indian, Italian, Continental, Asian, Desserts, Beverages. Descriptions, integer-paise INR prices, supplied tags, availability/search/categories. Reusable local photos with source/license records; local fallback. Safe optional local asset reference, no remote URL/upload/storage/modifiers/toppings. Exact manifest needs owner review before insertion. |
| D8 | Unavailable visible and labelled; archives hidden publicly, retained internally. Safe parent/restore and normalized uniqueness rules. |
| D9 | Fictional INR prices only; tax/categories/GST/charges/discounts/billing deferred. |
| D10 | Transactional audit, scoped replay/idempotency, optimistic versions, validation/concurrency protection. Full audit viewer/reporting deferred. |

## Baseline and preservation

- Verified local main/HEAD exactly `f9e72f86232fa9b5a2d6821667a373b47a444375`.
- Created/switched to `feature/m2-restaurant-configuration` from main before implementation edits. Initial sandbox .git write was denied; authorized elevated branch switch succeeded.
- Original proposal was already untracked owner-approved content. Preserve byte-for-byte; SHA-256 `EAD690E75437E590E80858E2B9F0F1230203E55A892DC74ED3A52702F8DB1FE3`.
- Existing development database must not be migrated without a separately reviewed concrete migration/target and owner approval. Test migrations use generated schemas in distinct localhost tableflow_test only.
- No commits, push, PR, merge, deployment or M3 authorized.

## Seed review gate

Exact manifest: [m2-seed-manifest.md](m2-seed-manifest.md). Owner explicitly approved it on 2027-01-01 through the seed-review question. It is implemented in `backend/app/modules/configuration/seed_manifest.json`, first verified in generated test schemas, and subsequently inserted into the existing development database under the separate rollout authorization recorded below.

## Verification log

- Initial M1 baseline: 7 unit passed and 17 integration setup errors because the separate test PostgreSQL service was not running. Starting only `db-test` resolved this; rerun **24 passed in 30.23s** before M2 changes were exercised.
- Docker inspection initially denied access to Docker config/engine in sandbox. No volume/data reset attempted.
- M1 regressions after new schema/routes: **24 passed in 36.35s**.
- First expanded backend run: 54 passed / 1 failed because the race test opened more logins than the deliberately low test throttle permits. Reused two independent sessions across race phases; throttle limits/assertions unchanged. M2-specific rerun: **15 passed in 55.47s**. Expanded rerun: **55 passed in 109.63s**; added unconfigured/nested-ID test then passed separately (1 passed in 3.98s). Final complete result is 61 passed, recorded below.
- Ruff lint/format and strict mypy currently pass (29 backend source files). Frontend lint/typecheck/production build pass; exact-money/local-asset unit tests **2 passed**. Existing dependency pins and both lockfiles unchanged.
- First browser launch pointed at incorrect ignored cache `.local/ms-playwright`; installed Chromium is under `.local/pw-browsers`. Failed test-server teardown was blocked by sandbox process permissions; inspected and terminated only the identified test server trees, then reran outside sandbox. A prematurely launched second run correctly refused occupied test ports.
- First functional browser run: public photo/location and M1 cases passed, while new specs exposed selectors needing accessible combobox names, saves requiring commit/refetch waits before reload, and an alert locator matching Next's announcer. Corrected specs without weakening behavior; final rerun passed all 24 cases.

## Implementation evidence

### Source and schema

New `catalog/models.py`, `floor/models.py`, `organization/configuration_models.py`, `core/scoped_models.py` and `configuration/` models/schemas/service/routes/seed implement scoped setup/menu. Shared commands own one transaction and use lock order staff session → branch → resource. Existing session/CSRF/Origin/throttle rules are retained; Manager is an explicit allowed role, with no Owner bypass of branch grants. Stable fictional identity constants moved out of the CLI into `organization/constants.py`, re-exported for M1 compatibility.

Reviewed [0002_configuration](../../backend/migrations/versions/0002_configuration_restaurant_configuration.py) adds nine tables: branch_profiles, service_schedules, service_date_exceptions, dining_areas, dining_tables, menu_categories, menu_items, configuration_audit and configuration_replays. It changes the membership role CHECK to include Manager. All branch-owned references are scoped; item/category and table/area use composite FKs. Upgrade does not alter identity/session/grant data. No booking-policy entity/reference or operational table-state/allocation column exists. M1 migration is unchanged.

Concrete offline forward SQL: [m2-migration-review.sql](m2-migration-review.sql), generated without a DB connection. Disposable tests cover empty upgrade/metadata/downgrade/reapply and populated M1 upgrade with session/account preservation. Downgrade refuses synthetic Manager memberships instead of deleting/demoting them. Existing development target has **not** been migrated; no live/development rollback or volume reset was attempted.

### Contracts and UI

Public: GET `/api/v1/public/branches`, `/public/branches/{slug}`, `/public/branches/{slug}/menu`. Branch selection is constrained to existing fictional branch identity; inactive org/branch is hidden. Static M1 `/public/info` and DB-independent liveness remain compatible; readiness now expects `0002_configuration`.

Authenticated: GET/PATCH `/branches/{id}/settings` (PATCH Owner only), GET/PATCH `/hours`, bounded GET/POST and scoped GET/PATCH for `/areas`, `/tables`, `/menu/categories`, `/menu/items`, `/hours/exceptions`. PATCH carries expected_version; POST/PATCH requires Origin/CSRF and an actor/action/branch-scoped Idempotency-Key. Same-key/same-payload replay returns committed result; mismatches/stale edits/parent conflicts return 409. No DELETE or booking-policy routes. Errors retain safe code/message/correlation envelopes. Read-only public DTOs omit staff/scope/audit/version metadata.

Frontend: `/menu`, `/locations`, enriched home; `/staff/menu`, `/staff/settings`, permitted shortcuts and unchanged M1 login/logout/access-check behavior. Native labelled forms and keyboard controls, exact string-to-paise conversion, archive confirmation, safe retry keys and preserved conflicting fields. Same-origin proxy adds only PATCH and Idempotency-Key forwarding, preserving 8 KiB mutation bound/no-store/header restrictions. Images use three local allowlisted identifiers with an accessible original plate fallback; no hotlinks/uploads/new runtime packages. Package manifest adds a dependency-free `test:unit` script, also included in CI and clean-source checks.

### Deliberate technical refinements from proposal

- All policy work removed under explicit D5 amendment; no policy-version acceptance test implemented. A schema/route absence assertion verifies the exclusion only.
- Profiles and weekly schedules are separate versioned branch aggregates, preserving existing branch schema/identity with no invented backfill. Weekly intervals and dated replacement arrays use bounded validated JSONB rather than separate interval rows. Branch locking serializes replacement/overlap validation; DB enforces scope/date/aggregate uniqueness, JSON array shape and closed-override shape. There is no interval-ID consumer in M2. This is not an allocation exclusion constraint or M3 reservation guarantee.
- One shared configuration service avoids duplicating auth/replay/audit/parent checks across these small command families. Domain models remain in catalog/floor/organization; no microservices, workers, broker or generic policy engine added.
- Initial limits count all retained category/item records (50/500), including archives, preventing unbounded hidden demo history. Technical limit changes need review for a larger deployment; cleanup is not implemented.

### Final verification results

All commands ran from repository root with the existing pinned Python 3.14.11 environment and Node 26.15.1/npm 11.21.3 selected through session-local PATH. No dependency installation, upgrade or lockfile regeneration was needed. Browser commands used existing Chromium in ignored `.local/pw-browsers`; elevated local execution allowed test-server cleanup, with generated schemas in the separate localhost `tableflow_test` database. No development fixture or migration was substituted.

| Actual command/check | Result |
| --- | --- |
| `backend/.venv/Scripts/python.exe -m pytest backend/tests/unit backend/tests/integration -o cache_dir=.local/pytest-cache --tb=short` | Exit 0, **61 passed in 87.36s**: 23 unit + 38 real PostgreSQL integration, including all original M1 cases |
| `backend/.venv/Scripts/python.exe -m ruff check backend scripts` | Exit 0, all checks passed |
| `backend/.venv/Scripts/python.exe -m ruff format --check backend scripts` | Exit 0, 40 files already formatted |
| `backend/.venv/Scripts/python.exe -m mypy --config-file backend/pyproject.toml backend/app` | Exit 0, 29 source files, no issues |
| `npm.cmd --prefix frontend run lint` | Exit 0 |
| `npm.cmd --prefix frontend run typecheck` | Exit 0, generated routes + strict TS |
| `npm.cmd --prefix frontend run test:unit` | Exit 0, **2 passed**, exact paise conversion and local-asset allowlist |
| `npm.cmd --prefix frontend run build` | Exit 0, production build with public/menu/location/login/workspace/menu editor/settings routes |
| `npm.cmd --prefix frontend run test:e2e -- --project=desktop` | Exit 0, corrected intermediate desktop gate **8 passed (42.2s)** |
| `npm.cmd --prefix frontend run test:e2e` | Exit 0, **24 passed (1.5m)**: 9 preserved M1 + 15 M2 cases across desktop/tablet/mobile |
| Migration upgrade/check/rollback/reapply and populated M1 preservation | Passed inside real PostgreSQL integration fixtures; Manager downgrade refusal also verified; no existing-data downgrade |
| `git diff --check` | Exit 0; new text files separately checked for trailing whitespace |
| `git diff --exit-code -- backend/migrations/versions/0001_foundation_foundation.py backend/uv.lock frontend/package-lock.json` | Exit 0, M1 migration and both lockfiles unchanged |
| Proposal SHA-256, branch/HEAD inspection | Original hash unchanged; feature branch based on exact accepted M1 commit, no commit made |

The final security review added synchronized category-archive/item-create competition and access revocation before replay (grant, user, role, branch). Those five checks passed separately and again in the final 61-test run. The database branch lock permits one compatible outcome and rejects the competing invalid transition; the stale-editor race uses independent connections, not sequential requests. Audit/replay counts prove one durable logical effect. Test database refusal guards remain intact. Scope/validation/retry tests call the real API and PostgreSQL.

Browser cases prove menu/category/search/price/unavailability, local image loading/fallback without remote image requests, profile and weekly/dated hour persistence through independent public reads, Owner/Manager/Kitchen boundaries, replay after a lost response, archive/restore, stale-edit recovery, API outage/retry, keyboard M1 login/logout and no overflow at 1440×1000, 820×1180 and 390×844. Only deliberate image/API outage and lost-response cases intercept traffic; normal workflows use real local services. No payment provider or later workflow was mocked or contacted.

### Screenshot evidence and photo integrity

Successful synthetic screenshots are retained in ignored `frontend/test-results/`. Visually inspected desktop menu and staff settings, mobile menu and tablet staff settings; layouts remain legible with no horizontal page overflow. Source photographs were also individually inspected after download. Examples:

- [Desktop menu](../../frontend/test-results/configuration-guest-menu-c-66280-hotos-fallback-and-location-desktop/menu.png)
- [Mobile menu](../../frontend/test-results/configuration-guest-menu-c-66280-hotos-fallback-and-location-mobile/menu.png)
- [Desktop staff menu](../../frontend/test-results/configuration-owner-menu-c-0b1c6--replay-and-archive-restore-desktop/staff-menu.png)
- [Tablet settings](../../frontend/test-results/configuration-manager-sett-58497-conflict-and-kitchen-denial-tablet/staff-settings.png)
- [Public location](../../frontend/test-results/configuration-guest-menu-c-66280-hotos-fallback-and-location-desktop/location.png)

Photo provenance/license requirements are recorded in the approved manifest and shipped [CREDITS.txt](../../frontend/public/menu-assets/CREDITS.txt), with the credits also displayed on the menu. All three source pages identified the named photographer and free Pexels License; license and terms were checked before download. Local JPEG sizes/SHA-256:

| Asset | Bytes | SHA-256 |
| --- | ---: | --- |
| pizza.jpg | 220773 | e4fc75aa747058accf537fd150d1eb90e15a8a31a59feb816c13c10bb124f309 |
| noodles.jpg | 81929 | 1b980e095ab832d41720849bd6950f5e22450605acea26cdeb75fc8b7dc2b426 |
| brownie.jpg | 78937 | 4cd7bf5a039b694466a9ef9371b2d82ddb2d225ad8393ec338e8bedaeecdfe5a |

### Final review and manual demo gate

Review covers branch/org scoping and nested references, explicit permissions, branch-lock ordering, parent-state races, duplicate side effects, optimistic versions, migration/downgrade safeguards, safe public DTOs, local asset allowlisting, unchanged dependency locks, secret exclusion and later-milestone omissions. No unresolved functional test failure remains. New source is uncommitted; the original proposal was already untracked and is preserved unchanged. The complete review diff is available as an ignored local review artifact `.local/m2-review.patch` (historical unchanged proposal excluded).

The original local-verification gate left development migration/seed unapplied and the development service stopped. The owner subsequently explicitly authorized the reviewed forward migration, backup, approved seed and private Manager provisioning on `127.0.0.1:5432/tableflow` only. The completed development rollout is recorded separately below; this does not change the earlier isolated-test evidence or constitute owner acceptance of M2.

README's local API/frontend commands then serve `http://localhost:3000`. Guest: home → menu search/categories/unavailability/photos → location/hours. Owner: sign in → menu create/edit price/availability/archive/restore → guest refresh; settings profile/setup/hours/dated change → reload. Manager: menu/setup/hours allowed, profile denied. Kitchen: configuration denied, M1 identity/access check preserved. Two staff contexts editing one version show conflict and retain losing input. No booking-policy/reservation/payment control. The automated equivalent has passed on isolated test schemas; owner manual acceptance of M2 remains pending.

### Known limitations and checks not run

Not production-ready or an accessibility/security certification. No tax/billing, bookings, payment, live occupancy, orders, reports, staff administration or M3 work. Audit/replay records are retained for the local demo; full retention/cleanup and database-administrator tamper resistance are not claimed. Three sample photos illustrate dishes; other menu items deliberately use a consistent local plate placeholder. Owner manual acceptance and newly authorized final clean-source/audit results are recorded below. Existing packages/locks were preserved. Remote CI outcomes belong to the resulting commit/PR; no deployment is authorized or claimed.

Harmless warnings: Node's native TypeScript unit import reports module-type detection (no package-wide module setting changed just to silence it); Playwright servers print FORCE_COLOR/NO_COLOR environment guidance. Initial test collection also found duplicate unit/integration module basenames; renamed the new unit file rather than weaken discovery. Early editing syntax/format/type errors were corrected before passing gates. Git reports LF→CRLF normalization notices under the existing Windows configuration; no global Git setting was changed. No warning was suppressed to obtain passing results.

## Existing local development rollout — authorized and completed 2027-01-01

This section records actual operations on the existing **development** database, distinct from the earlier disposable-schema test results. The owner explicitly authorized this forward migration/seed, required a verified backup and preservation checks, and requested private Manager provisioning and a running local demo. No application source, migration or approved manifest changed during this rollout.

### Preconditions and backup

- Remained on `feature/m2-restaurant-configuration`, based on accepted M1 commit `f9e72f86232fa9b5a2d6821667a373b47a444375`. Unrelated work was preserved. Original proposal SHA-256 remains `EAD690E75437E590E80858E2B9F0F1230203E55A892DC74ED3A52702F8DB1FE3`.
- Regenerated offline SQL from the actual `0001_foundation:0002_configuration` Alembic revision range and compared it with `m2-migration-review.sql`: identical after normalizing line endings/trailing whitespace. No reviewed SQL/migration edits were needed.
- `docker compose start --wait db`: exit 0, existing `tableflow-db-1` healthy. Used **start**, not container/database recreation. Verified existing named volume `tableflow_dev-data` mounted at `/var/lib/postgresql` and host port `127.0.0.1:5432`. `.env` content fingerprint remained unchanged throughout; no environment generation/reset was run.
- Verified configured and actual target `127.0.0.1:5432/tableflow`, PostgreSQL `public` schema, starting revision **0001_foundation**. Existing counts: 1 organization, 1 branch, 2 users, 2 memberships, 2 explicit branch grants, 5 staff sessions, 3 login throttle rows. Expected active Owner and Kitchen grants, fictional identity and Asia/Kolkata were present. No credentials or password hashes were displayed.
- Created ignored custom-format backup [tableflow-before-m2.dump](../../.local/m2-development-20270101T131251Z/tableflow-before-m2.dump), **16,679 bytes**, SHA-256 `a83f117399d7304aaa4c0486fac804c8bae2a2378dfa10ce0a1b274f8aa25c64`. This private backup contains authentication data and must remain outside Git and shared artifacts.
- Backup commands, all exit 0: `docker compose exec -T db pg_dump -U tableflow -d tableflow --format=custom` (binary output streamed directly to ignored file); `pg_restore --list` verified every M1 table and TABLE DATA entry including alembic_version; `pg_restore --file=/dev/null` fully decoded the archive without executing any restore SQL. Rechecked unchanged M1 record fingerprints after backup. No restore, downgrade, reset, volume deletion or database recreation occurred. Full restore into a database was deliberately not performed or claimed.

### Migration, preservation and seed evidence

| Actual development operation | Result |
| --- | --- |
| `backend/.venv/Scripts/python.exe -m alembic -c backend/alembic.ini upgrade 0002_configuration` | Exit 0; current revision verified as `0002_configuration` |
| `backend/.venv/Scripts/python.exe -m alembic -c backend/alembic.ini check` | Exit 0 after migration, and again after seed/Manager setup; no new upgrade operations detected |
| M1 preservation check before/after migration | Counts and database-side aggregate fingerprints over complete rows in all seven M1 identity/scope/auth tables matched; raw credential/hash values were not returned to chat/logs |
| `backend/.venv/Scripts/python.exe -m app.cli seed-configuration` | Exit 0; approved profile, 14 weekly periods, exact table assignments/capacities and all 28 dish fields checked against approved manifest |
| Same seed command repeated | Exit 0; every configuration/audit record fingerprint/count unchanged; no duplicate rows or audit events |
| Private `backend/.venv/Scripts/python.exe -m app.cli seed-manager` | Owner completed in separate interactive terminal with hidden password input; no assistant-selected/default password and no password sent through chat/tools |
| Manager/old-account verification | New Manager is active with explicit authorized branch grant. Existing organization, branch, Owner/Kitchen account and membership/grant records still match their pre-migration fingerprints, excluding only the intentional new Manager records |
| `.env`, reviewed SQL, original proposal | Preserved; no credentials overwritten |

Post-seed configuration counts before Manager provisioning: branch_profiles 1; service_schedules 1; service_date_exceptions 0; dining_areas 2; dining_tables 12; menu_categories 6; menu_items 28; configuration_audit 50; configuration_replays 0. No booking-policy records or workflows were added. The only intentional identity additions are Manager's account, membership and grant. Existing configuration records were not overwritten on rerun.

The ignored `.local/m2-development-state.json` records backup integrity, timestamps, aggregate preservation evidence and safe HTTP results. Helper scripts and backup are local operational evidence, not application code or material to commit. No automated migration/backup verification failure occurred. An initial read-only inspection command used a root-relative Python path from the backend directory; it failed before running and was corrected to `.venv/Scripts/python.exe`, with no database effect.

### Running demo and actual development smoke

Started hidden local services using existing pinned binaries and the previously verified frontend production build; no dependency install or fresh build was needed:

```text
backend/.venv/Scripts/python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --no-access-log --no-proxy-headers
```

```text
node node_modules/next/dist/bin/next start --hostname 127.0.0.1 --port 3000
```

API command runs from `backend`; Next command runs from `frontend` with the pinned project-local Node. Both use existing `.env`. Backend launcher PID 14632 (Uvicorn process 3248), frontend PID 15032. Ignored logs: `.local/m2-demo-backend.log`, `.local/m2-demo-backend.stderr.log`, `.local/m2-demo-frontend.log`, `.local/m2-demo-frontend.stderr.log`. Services are left running for owner review.

Actual development HTTP smoke passed: backend liveness/readiness, public home/menu/location and staff page shells/login, and all three local photo assets returned 200 (11 endpoints/assets). Same-origin proxied public APIs returned six categories/28 dishes, unavailable Thai Green Curry, expected Noida/Asia-Kolkata information and 14 weekly periods. Unauthenticated internal settings returned **401**. These are development read-only HTTP/data checks, not a newly rerun browser/authentication suite. The earlier 61 backend + 2 frontend-unit + 24 browser results remain separately attributed to isolated test schemas.

Owner manual review steps, using **localhost consistently**:

1. Open [home](http://localhost:3000/), [menu](http://localhost:3000/menu) and [location](http://localhost:3000/locations). Check search/categories, unavailable Thai Green Curry, fictional prices/contact, local images/fallback and lunch 12:00–16:00/dinner 18:00–23:00.
2. Open [staff login](http://localhost:3000/staff/login), sign in as `owner@juniper.example` with the existing private password; confirm workspace identity/Owner access check. Use [menu management](http://localhost:3000/staff/menu) and [settings](http://localhost:3000/staff/settings). Edit/save/reload a sample field and refresh a separate guest window to verify the public result.
3. Sign out, then sign in as `manager@juniper.example` with the privately provisioned password. Menu/areas/tables/hours are editable; restaurant profile/contact and Owner access check are denied.
4. Sign out, then use existing `kitchen@juniper.example`: limited M1 workspace remains, direct menu/settings configuration access is denied.
5. Optionally use two independent browser sessions to edit one saved record: first save wins; stale save shows conflict and preserves entered input until explicit refresh. No booking-policy, reservation, payment, ordering or live occupancy control is active.

Backend readiness: [http://127.0.0.1:8000/health/ready](http://127.0.0.1:8000/health/ready); local API docs: [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs). Use the frontend URL for staff login, not the backend origin.

**Stopped for owner manual review. No commit, push, PR, merge, deployment, M3, downgrade or data reset.**

## Owner manual acceptance and final pre-commit review — 2027-01-01

The owner completed the running local-development review and **accepted approved M2 subject to final pre-commit gates**, authorizing commit `feat: complete M2 restaurant configuration and menu management`, a normal push of `feature/m2-restaurant-configuration`, a PR targeting main and waiting for GitHub Actions. Merge, branch deletion, deployment and M3 remain unauthorized. The earlier stop-for-review statement above records the prior rollout handoff, not the current authorization.

Owner-reported manual acceptance evidence:

- Public home/menu/location, all six categories, supplied dietary labels, category filters and dish search worked. Daily lunch 12:00–16:00 and dinner 18:00–23:00 were displayed, including Sunday.
- Owner login/branch access succeeded. Paneer Butter Masala price changed, persisted and appeared publicly, then was restored to its original price.
- Manager could use menu/dining setup/hours; Owner-only profile/contact and Owner access checks were denied. Kitchen login worked without unauthorized configuration controls.
- Two sessions editing the same dish produced the expected stale-edit conflict and refresh/review recovery; original price was restored.
- Thai Green Curry availability changed publicly and was restored. A table capacity changed from 4 to 5, persisted, then was restored to 4.
- A dated closure for 2027-01-10 appeared publicly; deactivation removed it publicly and retained the record as Inactive.
- Archiving a menu item hid it publicly; restoring it returned it to the public menu.

These are the owner's observations, separate from automated assertions. A read-only development guard confirmed the retained inactive 2027-01-10 record and captured aggregate identity/grant/configuration/audit/replay fingerprints plus `.env` integrity before final clean-source verification. No seed/reset/downgrade is part of these final checks; manual review edits/history must be preserved.

### Review findings and historical M1 CI

Reviewed the complete modified and untracked source against accepted M1 and D1–D10: explicit role permissions and active grants, composite branch/org references, exact Origin/session CSRF, replay scoping and access revocation, expected versions, branch-lock/parent-state races, atomic audit/replay transactions, migration/downgrade guards, non-overwriting seed, integer paise and local image allowlist/license/credits. M1 identity service/routes remain unchanged. No genuine application-code correction was needed, no tests/security guards were weakened, and no reservation policy, booking, payment, ordering or AI implementation was introduced. The only final source-adjacent changes are workflow naming (`TableFlow checks`), documentation and adding the already-existing frontend unit command to AGENTS.md's command list.

Historical M1 remote CI was verified through GitHub's commit workflow API: accepted commit `f9e72f86232fa9b5a2d6821667a373b47a444375`, push event, workflow **M1 checks**, run **1**, conclusion **success**: [M1 Actions run 53070283395](https://github.com/ankitshri00132/TableFlow/actions/runs/53070283395). Earlier statements that remote M1 results were pending are historical pre-commit records, superseded by this verified outcome. Fetching origin confirmed no divergence between the accepted local base and origin/main before the M2 commit.

### Final local gate results

- Final existing-checkout backend: Ruff lint/format pass (40 files), strict mypy pass (29 source files), **61 tests passed in 83.26s** (23 unit + 38 real PostgreSQL integration), including disposable empty/M1-upgrade/metadata/rollback/reapply checks and all M1 regressions.
- Final frontend: lint, strict typecheck and production build pass; **2 frontend unit tests pass**; **24 browser cases passed in 1.2m**, desktop/tablet/mobile, real isolated API/PostgreSQL, M1 + M2 workflows.
- Locked dependency audits: complete frozen uv export audited by pip-audit, **68 applicable dependencies, zero known vulnerabilities**, exit 0. npm audit: **zero vulnerabilities at every severity**, exit 0. Existing lockfiles unchanged. Initial sandbox advisory-network/cache access was denied; authorized elevated audit with a fresh ignored cache succeeded. No advisory suppression or dependency upgrade.
- Reviewed index: exactly 59 M2 changed/new files including the immutable historical proposal. Full tracked-tree and staged-blob checks found no private/generated paths or actual root `.env` secret values. `.env.example`, both lockfiles, source and licensed assets/credits remain tracked. The staged proposal bytes match the unchanged working file/hash exactly; original M1 proposal/migration/lockfiles remain unchanged. The first staged whitespace check caught one surplus blank EOF line in the SQL review artifact; only that blank line was removed, leaving SQL statements unchanged, before repeating the check.
- `backend/.venv/Scripts/python.exe scripts/verify_clean.py`: **exit 0** in fresh ignored `.local/clean-check-a7b0aed2`. New Python environment and frozen uv install, strict npm clean install (185 added/186 audited, zero vulnerabilities), new random local credentials, separate Compose project and fresh dev/test databases/ports. Empty migration upgrade/metadata check, all lint/format/types, **61 backend tests (70.94s), 2 frontend unit tests, production build and 24 browser cases (1.2m)** passed. Verification containers stopped and their synthetic volumes were preserved. Both installed lockfiles are byte-identical to the reviewed originals. This is a source-only relocated working-tree check before first commit, not a literal Git clone.
- Post-verification development guard: **passed**. Existing organization/branch/staff/grants, business configuration, retained inactive 2027-01-10 closure, audit/replay records and `.env` matched the read-only pre-check snapshot. No development migration, downgrade, seed or reset was run during final review.
- Final `git diff --check` and changed-text whitespace review passed. Existing M1 migration, M1 proposal and both lockfiles remain unchanged. Original M2 proposal SHA-256 remains `EAD690E75437E590E80858E2B9F0F1230203E55A892DC74ED3A52702F8DB1FE3` and is included in the reviewed staging list.

Actual final audit commands: `uv export --project backend --frozen --no-hashes --no-emit-project --output-file .local/m2-final-audit-requirements.txt --quiet`; `backend/.venv/Scripts/python.exe -m pip_audit -r .local/m2-final-audit-requirements.txt --no-deps --disable-pip --progress-spinner off --cache-dir .local/m2-final-audit-cache --format json --output .local/m2-final-python-audit.json`; `npm.cmd --prefix frontend audit --json`. Advisory reports/exports are ignored local evidence. The existing full command table above applies to final lint/type/test/build checks; the final backend pytest invocation retained `-o cache_dir=.local/pytest-cache --tb=short`. The current CI workflow is labelled `TableFlow checks`; it retains pinned actions, locked installs, real PostgreSQL, all test/quality gates, audits and no deployment job. No required local check remains failing or skipped.

The earlier “not rerun” audit/clean-source limitations describe the initial implementation gate. This final section records the newly authorized checks and supersedes those specific limitations as results become available. M2 commit/push/PR/CI outcomes remain pending until recorded against the resulting commit.

### Initial commit, PR and CI timing correction

Created the authorized feature commit `9d5d75cbd5aeeff0183e7fef7f2be2b948808fc7` with message `feat: complete M2 restaurant configuration and menu management`, normally pushed only `feature/m2-restaurant-configuration`, and opened [PR #1](https://github.com/ankitshri00132/TableFlow/pull/1) targeting main. The committed original proposal's bytes/hash were reverified; all 59 reviewed paths were included and the working tree was clean. Main remained at accepted M1; no merge occurred.

Initial remote CI outcomes on that commit:

- [PR run 53150335677](https://github.com/ankitshri00132/TableFlow/actions/runs/53150335677): **success**, including 61 PostgreSQL/unit tests, 2 frontend unit tests, 24 browser cases, migrations/metadata, lint/types/build, both audits, unchanged-lockfile check and cleanup. Job logs confirmed counts and zero vulnerabilities.
- [Push run 53150265304](https://github.com/ankitshri00132/TableFlow/actions/runs/53150265304): **failure**, 61 backend tests/build passed, but one mobile browser persistence case timed out selecting the newly created table after reload (23 browser cases passed). Later audit/lockfile steps were skipped in this failed run; they were not represented as passing there.

Investigation found the browser test moved from table creation to dated-hours submission without asserting that the first save had completed/refetched. This permits overlapping async submissions (including CSRF rotation) and a reload before the test has established that the table was saved. The same reviewed code passed the PR run, all local runs and clean-source checks, showing why the missing synchronization was intermittent.

Scoped correction is **test-only**: explicitly await the table POST response, assert **201**, and wait for the persisted table option before another mutation; likewise assert **200** on the sequential area edit and dish price/restore saves, including restored option state. Existing persistence, stale-edit, role and public visibility assertions stay intact. No application/migration/dependency/security change, timeout increase, retry, fixed sleep, test deletion or assertion weakening. A first table-wait correction rerun passed all 24 cases (1.1m); the complete related wait correction then **passed frontend lint/typecheck, 2 unit tests and all 24 browser cases (1.1m), exit 0**. Latest remote CI will run against the follow-up commit and is reported in the PR/final handoff.

Development preservation guard still passed after retesting; the original proposal and approved migration remain unchanged. No development data reset/downgrade/seed and no M3 work occurred during this correction.

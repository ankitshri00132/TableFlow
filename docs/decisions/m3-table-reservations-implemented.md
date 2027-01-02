# M3 implementation record

Implementation authorized on 2027-01-02. Locally verified on isolated synthetic data. Owner acceptance pending.

## Approved decisions

| ID | Authorized implementation |
| --- | --- |
| D1 | Explicit local development/test no-payment demo, disabled by default. Owner publishes the first policy. Fail closed for production and deposit-required policies. |
| D2 | Web and standard phone parties of 1–6, one eligible active table, smallest fit and stable tie-breaking. Oversized parties see the clearly fictional contact placeholder. |
| D3 | 30-minute starts anchored to effective opening, today through local today +30 inclusive, 30-minute lead time. Asia/Kolkata, daily lunch 12:00–16:00 and dinner 18:00–23:00 with dated override precedence. |
| D4 | 90-minute dining and 15-minute reset within one service interval. Exact close and adjacent allocations allowed. |
| D5 | Ten-minute holds, one live per guest session per branch, explicit release, bounded lazy and periodic expiry. Confirmation strictly before expiry. |
| D6 | Branch-granted Owner and Manager run the reservation desk. Owner publishes policy. Preserve Kitchen denials and M1/M2 permissions. |
| D7 | Staff cancellation strictly before start, reason required. Manual no-show at or after snapshotted 15-minute grace after staff confirms non-arrival. Guest releases a hold only. |
| D8 | Compatible bookings retain terms. Invalidating edits block for confirmed bookings with unended allocation and atomically cancel affected live holds if there are no confirmed conflicts. |
| D9 | Fictional name, phone and optional notes, private staff detail and 24-hour same-browser recovery. Explicit local scrub after 30 days, preserving redacted lifecycle history. |
| D10 | Versioned local_no_payment only. All financial settings, amounts, cutoffs and processing deferred. |

## Verified starting point

GitHub PR #1 merged at `f6c1b5e08a81ab4ea25ca448de0e34f887fe08da`. [Main CI 53154048241](https://github.com/ankitshri00132/TableFlow/actions/runs/53154048241) succeeded. Fetched origin and matched the merge SHA. A direct switch to the old M1 main was safely blocked by the pending STATUS edit. Verified the worktree's tracked baseline tree matched the merge and main was an ancestor. Used the non-forced refspec `git fetch --no-tags . refs/remotes/origin/main:refs/heads/main`, then switched to `feature/m3-table-reservations` from main. HEAD, main and origin/main all resolved to the accepted SHA. Pending STATUS and proposal hashes matched before and after the switch.

Original proposal SHA-256 before implementation: `693A2AC6A6E70B1CB67FF93E195E561FBDC0BFA0AFC4F04D1AF4C39363ED78AA`.

Final proposal SHA-256 matches: `693A2AC6A6E70B1CB67FF93E195E561FBDC0BFA0AFC4F04D1AF4C39363ED78AA`.

## Implementation

- `backend/app/modules/reservations/` serves versioned policies, date-scoped availability, guest-session recovery, hold/confirm/release, phone bookings, staff detail, cancellation, manual no-show, expiry and retention. The latest published version is selected under the branch lock. Publication accepts the approved M3 values and records an immutable version. A booking stores a separate typed terms snapshot. The local demo switch and private key are explicit and are valid only in development/test with localhost origin and database host. A paid or malformed snapshot cannot use demo confirmation.
- M2 setup writes and reservation mutations serialize on the branch row. Staff mutations lock the staff session first and recheck active identity and branch grants after locking. Holds use server time sampled after the lock, take one active single table and occupy dining plus reset. Table ordering is capacity, M2 area sort order, normalized table label and stable ID. M2 has no separate table order column. Setup edits check proposed hours and capacity inside the write transaction, reject incompatible confirmed reservations with a count and sample safe references, and atomically release affected temporary holds when a save can proceed.
- PostgreSQL migration `0003_reservations` adds policy, guest-session, reservation, contact, allocation, audit, replay and throttle tables. It adds the required scoped unique table key to `dining_tables` and uses composite FKs for allocations and guest/policy associations. The GiST exclusion predicate applies to unreleased allocations and uses half-open UTC ranges with `public.gist_uuid_ops`. A trigger protects published policy versions. Downgrade refuses booking/policy/session/audit history and leaves shared `btree_gist` installed. Existing migrations are unchanged. [Reviewed offline SQL](m3-migration-review.sql).
- Public endpoints are under `/api/v1/public/branches/{slug}`. `GET /availability` is advisory and returns the reviewed policy/hours versions. `GET /reservations/session` bootstraps or recovers a branch-scoped browser session. `POST /reservations/holds`, `GET /reservations/{handle}` and `POST /reservations/{handle}/confirm|release` enforce that session. Staff routes under `/api/v1/branches/{branch_id}` expose Owner-only policy read/publication, a dated/paginated reservation list, scoped availability, private detail and phone/cancel/no-show commands. The M1/M2 authentication and configuration routes remain available. Public and list DTOs omit private contacts. Guest tokens stay in a dedicated HttpOnly/SameSite cookie, with stored digest and session-bound CSRF. Reservation command replays use keyed fingerprints and reference IDs. Staff detail reads use current grants. The proxy continues to bound bodies and preserves private response headers.
- The local expiry CLI sweeps up to 100 due holds per branch transaction and can run every 60 seconds with `--watch`. Relevant mutations also reclaim expired holds. Guest reads treat the deadline as authoritative while the persisted transition catches up. Contact scrubbing is an explicit bounded local command. The 30-day anchor is the later of the allocation end, including reset, or terminal action. Future/active contact details are retained and the command preserves redacted records.
- Next.js adds `/reserve`, `/staff/reservations` and the Owner booking-policy panel in `/staff/settings`. Public availability reflects effective service intervals. The guest workflow displays server-aligned hold expiry, no-payment terms, release and same-browser reload recovery. The staff desk shows date/status/pagination, table assignment, private detail and guarded actions. Phone booking uses the same allocator. See [manual demo instructions](../../README.md#m3-local-reservation-demo).

## Exact initial policy

Publication is manual. The first publication is version 1 with snapshot schema version 1 and mode `local_no_payment`. It allows 1–6 guests per single table, 30-minute start increments from each effective service opening, a 30-minute lead, and dates through local today +30 inclusive. Occupied time is 90 minutes of dining plus 15 minutes reset. Holds expire in 10 minutes and no-show eligibility begins 15 minutes after scheduled start with staff confirmation. Noida's unchanged schedule is 12:00–16:00 and 18:00–23:00 daily, subject to the existing dated overrides. No amount, cancellation refund cutoff, refund rule or payment record is part of the policy.

## Local verification

| Command or check | Actual result |
| --- | --- |
| `backend/.venv/Scripts/python.exe -m ruff check backend scripts` and `ruff format --check backend scripts` | Passed. 52 files formatted. |
| `backend/.venv/Scripts/python.exe -m mypy --config-file backend/pyproject.toml backend/app --cache-dir .local/mypy-cache` | Passed. 38 source files. |
| `backend/.venv/Scripts/python.exe -m pytest backend/tests/unit backend/tests/integration -q -o cache_dir=.local/pytest-cache --tb=short` | **73 passed in 123.57s**, including real PostgreSQL fixtures and all applicable M1/M2 assertions. |
| `backend/.venv/Scripts/python.exe -m alembic -c backend/alembic.ini upgrade 0002_configuration:0003_reservations --sql` | Generated and reproduced the reviewed offline SQL. Integration checked empty upgrade, populated-M2 upgrade and retention of M2 data, metadata drift, disposable rollback/reapply, populated downgrade refusal, extension namespace and direct overlap/scope constraint errors. |
| `npm.cmd --prefix frontend run lint`, `run typecheck`, `run test:unit`, `run build` | Passed. 2 frontend unit tests and production build with both new routes. |
| `npm.cmd --prefix frontend run test:e2e` | **30 passed in 1.5 minutes**, exit 0. All 24 M1/M2 cases and six M3 cases across desktop (1440px), tablet (820px), and mobile (390px). Successful fixture cleanup. |

The backend tests synchronize independent guest/guest and guest/staff requests for the last six-seat table. Another test queues confirmation on a real branch-row lock, advances to the exact expiry boundary and checks the sweep wins. Tests also cover interval adjacency, direct overlap rejection, cross-scope FK rejection, exact lead/grace boundaries, stale observations, write rollback, keyed retry and mismatch, policy version snapshots, closure races, role and CSRF checks, throttling, retention and guest privacy. The M2 no-policy assertions are scoped to the M2 router/revision, and M3-head checks verify the seed leaves policy unpublished and revoked users cannot read the new routes. The old public unavailability copy assertion now verifies the location page's reservation entry point. The no-policy boundary is separately exercised in backend tests.

Successful fictional screenshots in ignored Playwright results show a [desktop confirmation](../../frontend/test-results/reservations-owner-publish-d7ef9-e-manager-books-and-cancels-desktop/confirmation.png), [tablet desk](../../frontend/test-results/reservations-owner-publish-d7ef9-e-manager-books-and-cancels-tablet/desk.png) and [mobile confirmation](../../frontend/test-results/reservations-owner-publish-d7ef9-e-manager-books-and-cancels-mobile/confirmation.png). Browser coverage includes Owner publication, oversized party messaging, same-browser hold recovery and release, confirmation recovery, Manager phone booking and cancellation, and Kitchen denial. No contact forms or private details are present in the review screenshots.

### Failures, recovery and limits

- An initial PostgreSQL upgrade caught the missing scoped unique key for M2 tables. Added it to revision `0003_reservations` and verified the composite allocation FK against real PostgreSQL. Earlier testing also identified one further M2 schema-absence assertion and a fixture patch for an unused clock import. Corrected the historical boundary and fixture, then passed the full backend suite.
- The first targeted Chromium run passed the complete guest and Manager flow at desktop, tablet and mobile. The Kitchen test selected both the intended alert and Next.js's announcer. The assertion now targets the alert in main content. Windows sandbox teardown left two test servers holding their ports. The next run refused to reuse them. Identified their exact PIDs and terminated only those test servers before the full rerun. Browser traces are off. M3 automatic failure screenshots are off so contact form inputs and private detail stay out of artifacts.
- M3 uses approved fixed values with explicit publication. Broadening policy values, the public recovery window, or staff powers requires separate review. The branch-wide writer lock targets the fictional single-branch workload. The shared-peer throttle is intended for the local proxy. Scope and time boundaries were verified in isolation. This is not a load, production-privacy or cross-browser certification.
- No migration applied to an existing development database, no development policy published, no existing data or volume deleted. Remote CI was queried for the accepted M2 baseline only. The existing M3 CI workflow will exercise the migration and same fixtures when separately authorized. The lockfiles and original proposals stayed unchanged. No commit, push, PR, merge or deployment performed.
- Node logged the existing module-type and terminal-color notices. Checks passed without suppressing them. Local evidence uses the existing pinned lockfile environment and Chromium, not a separate clean installation or external deployment.

## Development pre-migration review and backup · 2027-01-02

The owner authorized review and backup only. `feature/m3-table-reservations` still points to accepted M2 merge `f6c1b5e08a81ab4ea25ca448de0e34f887fe08da` with the uncommitted M3 implementation. The original M3 proposal still hashes to `693a2ac6a6e70b1cb67ff93e195e561fbdc0bfa0afc4f04d1af4c39363ed78aa`. The M1 and M2 revisions and original proposals match the accepted baseline.

### Revision review

Regenerated offline SQL with `backend/.venv/Scripts/python.exe -m alembic -c backend/alembic.ini upgrade 0002_configuration:0003_reservations --sql`. It matches the [reviewed SQL](m3-migration-review.sql) exactly after normalizing line endings, at 6,063 bytes and SHA-256 `40e734c27b8289288e79551e0236bc867ce202f46b26106e6dac155fa8c40563`. The [Python revision](../../backend/migrations/versions/0003_reservations_table_reservations.py) SHA-256 is `bfbe495eaaf59ee9604eb55fbdcc071b5e0dc19e0a0612893cdb6e1c27c5c765`.

The forward SQL creates eight tables, indexes and a policy immutability trigger. The only change to an existing domain table is adding `uq_dining_table_scope_id` on `dining_tables(org_id, branch_id, id)`. The only existing row updated by the migration is the Alembic revision marker. The constraint addition takes a table lock. The migration is transactional PostgreSQL DDL and contains no domain data rewrite or seed. Composite foreign keys cover branch, reservation, table, policy and guest-session associations. The GiST exclusion constraint uses `public.gist_uuid_ops` for scope and table and `tstzrange(starts_at, ends_at, '[)')` for overlap, with the predicate `released_at IS NULL`. It accepts exactly adjacent ranges. Policy versions are unique within branch scope and the database trigger rejects updates and deletes. Booking commands enforce scope, state, replay and audit together under the branch lock. Earlier isolated PostgreSQL migration and concurrency results are recorded above. This preflight performed no migration or downgrade on any database.

| Approved decision | Review finding |
| --- | --- |
| D1 | Demo defaults to disabled, requires a development/test local target and explicit Owner publication, and rejects paid or malformed terms. The SQL publishes no policy. |
| D2 | Web and phone use one eligible table for parties of 1–6, with deterministic smallest-fit ordering and the fictional contact placeholder for oversized parties. |
| D3 | Application uses Asia/Kolkata business dates, effective weekly and dated service hours, a 30-minute slot grid and lead time, and a 30-day inclusive horizon. Read-only checks confirmed both approved service blocks on all seven days and 12 active tables with 42 seats. |
| D4 | Occupied ranges include 90 dining minutes and 15 reset minutes within one service block. Exact close and adjacent ranges are supported. |
| D5 | Web holds last ten minutes. A scoped partial unique index permits one persisted hold per guest session and branch. Explicit release and bounded lazy or periodic reclaim clear the hold. Confirmation samples server time after branch locking and rejects the exact deadline. |
| D6 | Current branch grants authorize Owner and Manager reservation operations. Publication is Owner-only and Kitchen is denied. |
| D7 | Staff cancellation is strictly pre-start with an enumerated reason. No-show is explicit and starts at the snapshotted 15-minute grace boundary. Guest mutations can release a hold. |
| D8 | Setup writes check conflicts under the branch lock, preserve compatible snapshots, reject incompatible confirmed reservations, and atomically release affected live holds when the change can proceed. |
| D9 | The scoped HttpOnly guest session lasts 24 hours. Contacts are separate from public DTOs, audit and replays. Explicit local scrubbing applies 30 days after the later of occupied end or terminal action. |
| D10 | Policy versions and booking snapshots use `local_no_payment`. Financial settings, payment artifacts and refunds remain outside the migration. |

No discrepancy was found between the approved D1–D10 boundaries, the reviewed SQL and the regenerated SQL. The policy's time and operating values are enforced by application validation. The database independently protects the version records, scoped links and allocation overlap.

### Verified development target and restore evidence

The configured connection is local development PostgreSQL 18.7 at `127.0.0.1:5432/tableflow`, schema `public`, revision `0002_configuration`. The separate test target is `127.0.0.1:5433/tableflow_test`. The existing `tableflow-db-1` container was started with `docker compose start --wait db` and used its existing `tableflow_dev-data` volume. Read-only catalogs showed `btree_gist` version 1.8 available and trusted, with no installed instance in development. The configured local role has database CREATE, public schema USAGE/CREATE, ownership of `dining_tables`, the needed REFERENCES grants and Alembic marker SELECT/UPDATE. The expected M3 schema objects and scoped table key are absent before upgrade.

- Archive [`tableflow-before-m3.dump`](../../.local/m3-development-20270102T083038Z/tableflow-before-m3.dump), **62,350 bytes**, SHA-256 `668011ba8798e5a7266dde3a1fb766aa002aa41ac296e2d5b6a8a19d6e4d017b`. Backup started **2027-01-02 08:30:38 UTC** and verification completed **08:30:43 UTC**. The archive remains private in Git-ignored `.local`.
- PostgreSQL 18.7 `pg_dump --format=custom --snapshot=<exported-read-only-snapshot>` exited 0. `pg_restore --list` found 109 TOC entries and TABLE DATA for all 17 tables. Full decode with `pg_restore --file=/dev/null` exited 0. A full `pg_restore --exit-on-error --single-transaction` into a fresh PostgreSQL container on a private tmpfs with networking disabled and no port published also exited 0. The scratch database matched all 17 table counts and fingerprints, the Alembic revision, and the 127-column, 56-index and 204-constraint catalog counts. The scratch container was stopped and removed automatically.
- Baseline and post-backup source snapshots matched across all 17 tables. The baseline has 1 organization, 1 branch, 3 users, 3 memberships, 3 branch grants, 15 staff sessions, 5 login throttle rows, 1 branch profile, 2 dining areas, 12 dining tables, 1 weekly schedule, 1 dated exception, 6 menu categories, 28 menu items, 62 configuration audit events, 12 configuration replay records and 1 revision marker. Aggregate SHA-256 fingerprints over canonical rows are in [the private verification manifest](../../.local/m3-development-20270102T083038Z/verification.json) (manifest SHA-256 `e519765ea574b65b0e66b37a9337defe4d2c0700460408e4a45638a447a8d59e`). No raw identities, credentials, session records or contact details were output. The archive is a full single-database backup. PostgreSQL cluster-global role definitions are outside its scope; the scratch restore provisioned the same database-owner role name independently.
- Development stayed at `0002_configuration`. The `.env` hash and development row fingerprints matched before and after backup. No restore targeted development, no migration or booking policy was applied, and no seed or database reset ran. `docker compose stop db` returned the development container to its initial stopped state. The existing `tableflow_dev-data` volume was still attached.

### Separate migration approval

No technical blocker was found for the reviewed local target. After separate approval, start the existing development container, recheck the target and exact `0002_configuration` revision, and run the pinned revision from `E:\TableFlow` while application writes are paused:

```powershell
docker compose start --wait db
backend/.venv/Scripts/python.exe -m alembic -c backend/alembic.ini upgrade 0003_reservations
```

Before application startup, verify revision `0003_reservations`, metadata, the extension in `public` and its `public.gist_uuid_ops` operator class, preservation fingerprints and an empty booking-policy table. This approval gate does not include policy publication.

## Approved development migration applied · 2027-01-02

The owner separately authorized the forward migration on the existing local development database only. The checkout remained on `feature/m3-table-reservations` at accepted M2 merge `f6c1b5e08a81ab4ea25ca448de0e34f887fe08da`. The original M3 proposal, reviewed SQL and Python migration matched the preflight checksums before and after application. Fresh offline SQL reproduced the approved SQL. The accepted backup still hashed to `668011ba8798e5a7266dde3a1fb766aa002aa41ac296e2d5b6a8a19d6e4d017b`; the manifest hash, archive size, full-restore evidence and all 17 live table fingerprints matched. A replacement backup was unnecessary.

Application writers were already stopped. A local process and listener check confirmed that state before starting PostgreSQL. Read-only checks found no other client on the development database before the upgrade. The pre-migration target was PostgreSQL 18.7 at `127.0.0.1:5432/tableflow`, schema `public`, revision `0002_configuration`. The same configured migration role and required privileges were confirmed, and `btree_gist` 1.8 was available to install.

| Actual command from `E:\TableFlow` | Result |
| --- | --- |
| `docker compose start --wait db` | Exit 0. Existing `tableflow-db-1` started and became healthy. |
| `backend/.venv/Scripts/python.exe -m alembic -c backend/alembic.ini upgrade 0003_reservations` | Exit 0. Applied only the approved forward revision. Started at 08:43:45 UTC. |
| `backend/.venv/Scripts/python.exe -m alembic -c backend/alembic.ini check` | Exit 0. No new upgrade operations detected. Verification completed at 08:43:49 UTC. |

Read-only catalog verification confirmed `0003_reservations`, `btree_gist` 1.8 in `public`, the qualified `public.gist_uuid_ops` UUID operator class, all 12 validated scoped foreign keys on the new tables and the composite dining-table key. The valid GiST exclusion constraint uses `released_at IS NULL` and `tstzrange(starts_at, ends_at, '[)'::text)`. The enabled `booking_policy_immutable` trigger runs before row updates and deletes. All eight new tables are empty, including `booking_policies` and `reservations`. All 16 existing M1/M2 domain and operational table fingerprints match the verified backup, including staff credential records and branch grants. The Alembic revision marker is the sole expected data difference. The original `.env`, container identity and attached `tableflow_dev-data` volume matched before and after.

The evidence is in the [ignored migration verification record](../../.local/m3-development-migration.json). Verification inspected the actual development catalog and compared data fingerprints. Constraint rejection behavior was previously exercised in isolated PostgreSQL tests. This rollout made no trial writes to the new tables. PostgreSQL remains running with the application stopped; demo startup and Owner policy publication remain separate steps. See the [manual acceptance instructions](../../README.md#m3-local-reservation-demo).

## Owner manual acceptance and phone correction · 2027-01-02

The following evidence was reported by the Owner from the local development demo before the phone correction:

- The public page blocked booking until the Owner published policy version 1. Date and party-size search showed lunch and dinner slots. The 10-minute countdown, explicit release, fictional guest confirmation and same-browser recovery worked.
- On Jan 3, 2027, the 13:00 four-guest web booking received T05 and the concurrent-time four-guest Manager phone booking received T06. Manager cancelled the T06 booking and saw `CANCELLED`.
- The six-guest 14:00 booking received T12. For six guests, lunch starts from 12:30 through 14:00 were unavailable, and 12:00 remained available.
- Kitchen navigation hid Reservations. Direct access displayed “Your role cannot access reservations”. An attempted active closure for Jan 3 was blocked and reported two confirmed reservations and their references.
- On Jan 4, 2027, independent Edge and Brave guest sessions saw the same six-guest 13:00 slot. Edge obtained a hold and Brave received “That time is no longer available. Search again for alternatives.” After the 10-minute hold expired, the guest saw an expiration message and fresh search showed 13:00 available again.

Both forms share a fixed **+91** prefix and accept exactly 10 ASCII digits in the adjacent field. The web confirmation and staff phone-booking APIs both validate the raw phone string through the same contact model. Length, letters, whitespace, punctuation, non-ASCII digits, an entered country code and non-string values are rejected. Validation responses provide a safe format hint. The existing contact-write path stores new phones as `+91` followed by ten digits. This correction changes no schema, performs no legacy rewrite and adds no messaging or identity verification. Final Owner review of the correction is pending.

### Final local checks

| Command or check | Result |
| --- | --- |
| `backend/.venv/Scripts/python.exe scripts/verify_clean.py` | Exit 0 in ignored `.local/clean-check-7b29d322`. Frozen uv install and strict npm clean install passed. The script used a distinct Compose project, isolated databases and generated test schemas, then stopped those containers with their synthetic volumes preserved. |
| Inside clean copy, `python -m ruff check backend scripts`, `python -m ruff format --check backend scripts`, `python -m mypy --config-file backend/pyproject.toml backend/app` | Passed. 52 files already formatted and 38 source files type-checked. |
| Inside clean copy, `python -m pytest backend/tests/unit backend/tests/integration` | **74 passed in 97.93 seconds**. Both booking APIs rejected malformed inputs, saved valid input in canonical form, and preserved a legacy-format contact in the disposable schema. Existing M1–M3 regressions passed. |
| Inside clean copy, `python -m alembic -c backend/alembic.ini upgrade head` and `python -m alembic -c backend/alembic.ini check` | Passed on the isolated fresh database. Integration checks also verified metadata, populated-M2 upgrade, and guarded disposable rollback/reapply. Regenerated offline `0002_configuration:0003_reservations` SQL matches the reviewed SQL. |
| Inside clean copy, `npm.cmd --prefix frontend run lint`, `run typecheck`, `run test:unit`, `run build`, `run test:e2e` | Passed. **2 frontend unit tests and 30 Chromium cases** across desktop, tablet and mobile. Both forms reject invalid entries and accept the valid fictional input. Staff details show the canonical saved number. Browser time was 1.6 minutes. |
| `uv export --project backend --frozen --no-hashes --no-emit-project --output-file .local/m3-final-audit-requirements.txt --quiet`, `backend/.venv/Scripts/python.exe -m pip_audit -r .local/m3-final-audit-requirements.txt --no-deps --disable-pip --progress-spinner off --format json --output .local/m3-final-python-audit.json`, and `npm.cmd --prefix frontend audit --json` | All exited 0. Python checked 68 locked dependencies with zero known findings. npm reported zero vulnerabilities at all severities. Both lockfiles match the original and the clean copy. |

Reviewed the full M3 patch against the accepted baseline and verified that application files outside this correction match the preceding review. The follow-up changes validation and the shared contact write path. The review checked branch scoping, locking and allocation, replay, payment boundaries, and private contact handling. No additional required correction was identified. The original proposal SHA-256 still matches `693a2ac6a6e70b1cb67ff93e195e561fbdc0bfa0afc4f04d1af4c39363ed78aa`. The [full follow-up review diff](../../.local/m3-acceptance-review.diff) includes tracked and untracked source changes.

Read-only fingerprints for all 25 existing development tables and the `.env` matched before and after the follow-up. Existing manually created reservations and legacy phone contacts were preserved. The running development demo was left as-is. The corrected application was exercised in the isolated clean build. This verification used local Chromium and PostgreSQL. Remote M3 CI and Owner acceptance of the new phone fields remain pending. The existing Node module-type and terminal-color warnings and the pip-audit hash guidance were informational.

## Final M3 pre-commit review · 2027-01-02

The Owner manually accepted the corrected phone layout and validation. Both booking forms show the fixed **+91** prefix inside one bordered field and accept exactly ten digits. The two screenshots use the fictional number `0000000000` in intercepted mobile browser previews with writes blocked. [Guest confirmation form](../../.local/m3-phone-layout-guest.png) · [Manager phone booking form](../../.local/m3-phone-layout-manager.png).

Reviewed the tracked and untracked worktree against accepted M2 merge `f6c1b5e08a81ab4ea25ca448de0e34f887fe08da` on `feature/m3-table-reservations`. The earlier complete review patch still matches outside the stylesheet and the reservation browser spec, before adding this review record and the status entry. The last application change is confined to `frontend/app/globals.css`. The browser spec verifies the prefix is inside the border, only the digits field is editable, the unified field matches the name field’s height, and focus and exact-digit validation still work. The shared input semantics, raw API validation, `+91` canonical storage, legacy contact reads, permissions and booking behavior match the earlier accepted implementation.

| Approved boundary | Final review |
| --- | --- |
| D1 and D10 | Explicit localhost development/test demo and Owner publication are still required. Deposit-required terms fail closed. Payment, refund and financial policy remain outside M3. |
| D2–D4 | One active eligible table for 1–6 guests. Capacity and stable smallest-fit ordering, the existing Noida hours and Sunday service, dated overrides, 30-minute grid and lead, 30-day inclusive horizon, 90-minute dining and 15-minute reset remain in place. |
| D5 and D7 | The branch lock, active-only GiST backstop and pinned terms protect the ten-minute hold deadline, explicit release, pre-start staff cancellation and manual no-show after grace. |
| D6 and D8 | Scoped Owner/Manager operations, Owner-only publication, Kitchen denial and locked configuration conflict checks remain in place. |
| D9 | The original guest-session recovery, staff-only private contact detail, redacted audit/replay, and retention boundary are preserved. Both forms still send only the digits and both APIs validate them before storage. |

### Verification on the final worktree

| Check | Result and evidence boundary |
| --- | --- |
| `npm.cmd --prefix frontend run lint`, `run typecheck`, and `run build` | Reran after the layout change. All exited 0. The Next.js production build generated the guest and staff reservation routes. |
| `npm.cmd --prefix frontend run test:unit` | Reran after the layout change. **2 passed**, exit 0. |
| `npm.cmd --prefix frontend run test:e2e` | Reran the full suite against the final build. **30 passed in 1.3 minutes**, exit 0, across desktop, tablet and mobile. The earlier focused reservation rerun also passed **6 in 35.5 seconds**. Both runs used isolated PostgreSQL fixture schemas. The test service was stopped with its volume preserved. |
| Backend lint, format, mypy and pytest | Earlier clean-source evidence applies to the unchanged backend. Ruff lint and format and strict mypy passed, with 52 formatted files and 38 type-checked sources. **74 backend tests passed in 97.93 seconds**, including real PostgreSQL integration. Commands are in the preceding check matrix. |
| Isolated migrations and metadata | Earlier clean-source empty upgrade and `alembic check`, populated-M2 preservation, disposable downgrade/reapply and guarded downgrade checks passed. The migrations are unchanged, and a fresh offline compile of `0002_configuration:0003_reservations` matched the reviewed SQL. |
| Clean-source run | Earlier `backend/.venv/Scripts/python.exe scripts/verify_clean.py` exited 0 in `.local/clean-check-7b29d322`. That run predates the final CSS and browser assertion changes. The affected frontend checks were rerun independently on the final worktree. |
| Locked dependency audits | Earlier frozen Python export and pip-audit checked 68 dependencies with zero known findings. npm audit reported zero findings, and both exited 0. Verified both lockfiles still match the accepted baseline and the clean copy. |

All 25 development table fingerprints and the `.env` checksum matched before and after the review. Development is still at `0003_reservations` on the original volume. Published policy, existing bookings, and legacy contact values were preserved. The localhost demo remained up, and both booking pages, their scripts, and the public proxy returned HTTP 200.

The [full final review diff](../../.local/m3-final-precommit-review.diff) includes all 41 changed paths, including untracked source. The changes cover reservation backend, schema and tests, public and staff UI and browser tests, and project documentation. Only the stylesheet and browser spec changed in the latest layout adjustment. The reviewed migration SQL, original proposal and older migrations retain their checksums. The proposed file set was checked for private paths, local credential values and common secret signatures. The two screenshots, backups, logs, local tooling, and generated output remain ignored. No staging or remote actions were taken.

No blocker was found for Owner review. Verification was local on Windows and Linux-container PostgreSQL with Chromium desktop/tablet/mobile projects. M3 remote CI remains pending. The demo secret remains session-local, and the informational Node module-type, color and audit guidance remain present.

## Owner acceptance and PR authorization · 2027-01-02

The Owner accepted the M3 implementation, manual review, phone correction and final pre-commit verification. Authorized the commit `feat: complete M3 table reservations and allocation`, a normal push of `feature/m3-table-reservations` to origin and a PR targeting `main`. The complete 41-file worktree diff was reproduced byte for byte against the reviewed snapshot before recording this acceptance and updating STATUS. Local evidence remains 74 backend tests, 2 frontend unit tests and 30 Chromium cases, with frontend checks rerun after the final phone layout adjustment. This authorization does not include merging, deployment, branch deletion, development database changes or M4.


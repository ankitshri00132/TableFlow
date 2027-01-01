# M2 proposal: restaurant configuration and menu

Prepared: 2027-01-01. Status: **Proposal only; awaiting explicit owner approval.**

This document authorizes nothing by itself. M2 application implementation, dependency installation, migrations and external actions have not begun in this planning task. All recommendations below, including seed data and permission choices, remain unapproved until the owner accepts them. Approval should identify any changes to the decision table in section 12.

## 1. Sources, baseline and inspection findings

The milestone boundary comes from [PLAN.md](../PLAN.md), M2: “Seed one org/branch, areas/tables/hours/policy and public site/menu, protected menu/config UI. Scope tests, price snapshots planned.” Product detail comes from [PRODUCT.md](../PRODUCT.md) sections 4–7, 10–13 and 19; technical contracts from [ARCHITECTURE.md](../ARCHITECTURE.md); screens from [DESIGN.md](../DESIGN.md); verification from [ACCEPTANCE.md](../ACCEPTANCE.md). [AGENTS.md](../../AGENTS.md) governs scope, security, data and approval. Also reviewed [README.md](../../README.md), [STATUS.md](../../STATUS.md), the [M1 proposal](m1-foundation.md), [M1 dependency record](m1-dependencies.md), the coding guide and `frontend/AGENTS.md`.

Read-only local inspection found a clean working tree before creating this proposal. Local HEAD is `f9e72f8` (`feat: complete M1 foundation and staff authentication`). No remote inspection was performed. STATUS records accepted M1 and reports 24 backend tests (7 unit, 17 PostgreSQL integration) and 9 browser cases. Those are historical results, **not tests rerun during this proposal**. STATUS's pending commit/push wording predates the local commit; remote push/CI outcomes cannot be inferred from local HEAD.

| Existing implementation inspected | Implication for M2 |
| --- | --- |
| `organization/models.py`: organization name/active; branch organization, slug, name, timezone/active | Extend the existing organization/branch, preserving seeded IDs, grants and credentials; do not create a second brand/branch |
| `identity/models.py`, service/routes/schemas: owner and kitchen only, explicit grants and active-state checks | Manager is a schema/authorization extension requiring approval; owner continues to require an explicit branch grant |
| Server sessions, exact Origin, rotating CSRF, persistent login throttles | Reuse these controls on every configuration mutation; no replacement auth system |
| `0001_foundation`: seven identity/scope tables; scoped membership FKs | New forward migration(s), never edit M1 history |
| `main.py`: static `/public/info`, DB-independent liveness, readiness pinned to `0001_foundation` | Preserve M1 info response keys and liveness; update expected readiness revision for M2 |
| Next API forwarding: GET/POST only, 8 KiB mutation limit, selected headers, no-store | Deliberately add PATCH and idempotency header forwarding; retain request size and header restrictions |
| `lib/api.ts`: POST-only mutation helper, discards error codes/correlation IDs | Extend helper for PATCH/retry keys and safe conflict feedback; retain fresh CSRF per submission |
| Public `/`, staff login and minimal `/staff`; existing CSS artwork, fonts and tokens | Evolve these screens, retain login/logout and owner-check behavior, and avoid unrelated redesign |
| Alembic metadata imports only identity/organization | Register new model metadata explicitly |
| Development seed inserts identity only and preserves existing accounts/grants | Add a separate explicit configuration seed; do not overwrite edited configuration on rerun |
| Unit/integration tests, browser specs, isolated fixture scripts and CI | Preserve test-database guards, migration checks and M1 assertions; add real configuration workflow tests |

Files inspected include the initial migration and Alembic environment, backend core configuration/database/security/error patterns, identity and organization modules, CLI, both backend test directories, Next pages/layout/styles/proxy/client, Playwright configuration/specs, fixture runner scripts, manifests and CI. No ignored `.env`, credentials or production data were needed. No dependency currency/security claim is made beyond the historical M1 record; retain existing pins and lockfiles.

### Document tensions to resolve before implementation

1. PRODUCT sections 6/19 call policy values proposals; AGENTS lists ₹200, inclusive 24h and 10-minute holds as defaults, while accepted M1 documents explicitly leave future business defaults unapproved. Preserve these as recommended M2 values and seek explicit approval rather than assume M0 approved them.
2. PRODUCT section 10 says kitchen/manager can mark dishes unavailable; section 11's permission table gives menu price/availability to manager/owner. Recommended M2 resolution: owner/manager manage menu; kitchen remains unable to mutate configuration. A kitchen-only availability action needs explicit approval if wanted.
3. DESIGN includes staff membership administration within settings, but PLAN's M2 gate is branch/menu configuration. Recommend defer staff administration UI, invitations, password recovery and role assignment APIs; provision any manager locally with private credentials.
4. Architecture lists physical table state and modifiers/tax references in the eventual model. PLAN assigns floor workflows to M5, order snapshots to M6 and bills to M7. M2 table setup must not implement occupancy/reset, and menu editing must not claim historical-order snapshots are tested.
5. Existing ACCEPTANCE begins “All tests are planned”; current M1 evidence is in STATUS. Treat its domain matrix as future requirements, not as a statement that M1 remains untested.
6. Previously identified check-in versus seating/session creation and waitlist discrepancies remain deferred to M3/M5. They do not justify adding reservations or a waitlist to M2.

## 2. Objectives, scope and exclusions

M2 makes Juniper Table's public information and menu come from persisted, scoped configuration, and lets authorized staff maintain that configuration through the UI. Its complete demonstration is: staff edits a price/availability or opening interval, saves it, reloads, and a guest sees the committed change without signing in.

| Requirement / plan item | M2 delivery | Later boundary |
| --- | --- | --- |
| PUB-01 | Responsive home, menu and single-location information with contact/hours | Reservation interface in M3/M4 |
| M2 branch/menu | Editable public restaurant profile, branch information, areas, tables, weekly hours and dated exceptions | Branch creation/chooser and multi-branch UI remain excluded |
| M2 policy | Persist immutable booking policy versions and owner-controlled current policy | Availability, holds, cancellation/refund enforcement in M3/M4 |
| MEN-01 | Categories/items, integer-paise prices, supplied dietary labels, availability, ordering and archive | Order-line snapshots implemented and verified in M6 |
| ACC-01 / I7 | Staff permission matrix and branch/org-scoped queries and references | No general staff administration |
| AUD-01 foundation | Minimal transactional history of M2 configuration changes | Audit browsing/reports/exception queue remain M8 |

Include one fictional brand and the existing single active branch, Asia/Kolkata, existing cream/forest design, and synthetic configuration/menu fixtures. The restaurant profile is limited to name, introduction/cuisine and supplied public contact/location text. Do not build a CMS, theme editor, media library or organization management interface.

Exclude reservations, slot availability, booking writes, allocation ranges, payments/providers, workers, notifications, live floor status, dining sessions, ordering/kitchen tickets, bills/receipts, analytics and audit UI. Also exclude AI, SaaS/signup/billing, multi-branch operations, delivery, inventory, hardware, external maps integrations and real merchant/customer data. No new runtime dependencies are expected. Simple menu modifiers, file uploads and tax calculation are excluded from the recommended M2 slice, subject to section 12 approval.

## 3. Customer and staff workflows

### Guest

1. Visit `/`: see the fictional brand introduction, cuisine, menu link, published hours and location summary. Public content comes from the API, with loading/error/retry states. Keep the M1 API connectivity behavior available.
2. Visit `/menu`: browse categories in staff-defined order, search name/description locally over a bounded menu, inspect descriptions, INR prices and restaurant-supplied dietary labels. Show active but temporarily unavailable items with a clear label. Archived items/categories are omitted.
3. Visit `/locations`: see one fictional location, timezone, weekly service periods and dated exceptions. Missing optional contacts are omitted; fictional contact/address text is clearly labelled. No branch selector or fabricated real phone/address.
4. See “Online reservations are not available in this prototype yet.” Do not show a working Reserve/Pay control or infer free tables from configured capacity.
5. Refresh or return to the page after a staff change: see fresh committed data. Refetch on focus/reconnect; no WebSocket, live-update guarantee or shared caching in M2.

### Owner / authorized manager

1. Sign in through unchanged M1 session/CSRF flow. `/staff` adds permitted Menu and Settings shortcuts, keeping the existing identity and owner access check.
2. In settings, edit allowed public profile/branch details. Branch timezone and slug are displayed read-only for M2; changing identity/routing is outside this slice.
3. Create/edit an area, then create/edit a table with label, capacity and active flag. Deactivate a table without deleting its identity. This is configuration, not a floor availability control.
4. Edit weekly split service periods; save the complete weekly schedule atomically. Add a dated closure or replacement schedule and review its local date/timezone.
5. Owner reviews current booking policy, changes fields and saves a new immutable version. The UI says these settings configure future booking functionality; M2 accepts no booking or payment.
6. Create a menu category and item; edit description/price/order/dietary tags, toggle availability or archive. Reload to confirm persistence, then open the public menu to verify the result.
7. If another staff member saved first, a stale version gets a conflict; preserve the unsaved form, show a refresh/review action and require a deliberate resubmit. Do not overwrite silently.

### Kitchen / unauthenticated visitor

Kitchen retains its M1 identity workspace and owner-check denial. Recommended M2 permissions give it no configuration editor or internal configuration endpoints; it can browse the same public menu as any diner. Guests cannot access staff data through URLs or direct API requests. Unsupported host/waiter/cashier roles are not introduced early.

## 4. Frontend pages, components and affected files

| Route | Proposed interface |
| --- | --- |
| `/` | Existing brand artwork/tokens, API-backed introduction and hours/location summaries, Menu/Location links and honest prototype status |
| `/menu` | Category navigation/filter, search, item cards, price, dietary and unavailable labels, allergy notice and empty/error states |
| `/locations` | Single location panel, weekly split hours, dated changes, timezone and clearly fictional contact text |
| `/staff/login` | Preserve behavior; update only obsolete milestone copy if necessary |
| `/staff` | Preserve identity/logout/check; add role-appropriate M2 links |
| `/staff/menu` | Category/item lists, archive filter, create/edit forms, availability switch and explicit archive confirmation |
| `/staff/settings` | Profile/branch, areas/tables, weekly hours/dated exceptions, owner-only policy tab; no membership tab |

Prefer semantic native forms and buttons: labelled text/textarea/select/time/date/number inputs, form error summary and field hints, INR amount input, status labels, confirm dialog with focus return, loading/empty/retry panels, stale-edit banner and stable lists. Reuse existing CSS tokens and 48px controls; use text as well as color. Tables become stacked records or scroll within a labelled region on small screens, without page overflow. No drag-and-drop dependency; numeric sort order is sufficient.

Place focused UI code in `frontend/features/configuration/` and `frontend/features/menu/` as needed, shared staff navigation/form primitives in `frontend/components/`, and typed DTOs/API helpers in `frontend/lib/`. Extend existing `app/(public)` and `app/(staff)/staff` pages plus layout/styles only as needed. Read installed Next documentation as required by `frontend/AGENTS.md` before any frontend implementation. Do not add a client state/query/UI framework for this milestone.

Extend `frontend/app/api/v1/[...path]/route.ts` with PATCH only; GET/POST remain supported. Forward only the additional required `Idempotency-Key` header, never arbitrary proxy identity headers. Keep 8 KiB mutation limit, timeout, cookies, Origin/CSRF forwarding, no-store and safe error behavior. Bound each schedule payload to fit that limit; no image bytes. Extend `mutate` to accept method/key and preserve safe error `code` and `correlation_id` for actionable conflicts.

## 5. Backend responsibilities and proposed API contracts

Keep the synchronous modular monolith, current engine/session factory and Pydantic/SQLAlchemy/Alembic stack. Routes parse and authorize, services own transactions, scoped queries run in the supplied transaction. Reuse security helpers rather than duplicate auth logic. New configuration mutations must check current actor, active scope and CSRF inside their transaction, not rely on a separately cached `/me` response.

- `organization/{models,schemas,service,routes}.py`: existing identity plus profile, branch settings, service schedule and policy versions.
- `catalog/{models,schemas,service,routes}.py`: menu categories/items and public projection.
- `floor/{models,schemas,service,routes}.py`: area/table configuration only. No occupancy, allocation or reset routes.
- `identity/`: reusable permission/scope checks and manager role only if approved. Preserve owner-only `/access-check`.
- `audit/`: minimal append-only configuration event writer, with no public/staff audit search route yet.
- `core/` or a small shared persistence module: narrowly scoped mutation replay records; no job/event framework.
- `main.py`, migrations metadata imports and `cli.py`: register routes/models, advance readiness expectation, add explicit configuration fixture command.

All paths below have prefix `/api/v1`. `{b}` means an authenticated, explicitly granted branch UUID. Public branch identification is tied to the existing configured fictional branch, not global lookup by a possibly nonunique slug across organizations.

| Method/path | Contract and access |
| --- | --- |
| GET `/public/info` | Preserve M1 `name`, `timezone`, `stage` keys and DB-independent baseline behavior; new content uses endpoints below |
| GET `/public/branches` | Safe projection of the single published active branch; no internal branch/grant enumeration |
| GET `/public/branches/{slug}` | Public branch/profile, timezone, weekly hours and bounded date exceptions; inactive/unconfigured/unknown returns 404 |
| GET `/public/branches/{slug}/menu` | Active categories and nonarchived items, stable order, public price/labels and availability; no staff/audit/policy internals |
| GET `/branches/{b}/settings` | Owner full settings; manager read-only public profile/setup summary, excluding policy internals |
| PATCH `/branches/{b}/settings` | Owner-only partial profile/contact update plus `expected_version`; operational edits use the separate routes below |
| GET, POST `/branches/{b}/areas` | List/create scoped areas; owner/manager |
| PATCH `/branches/{b}/areas/{id}` | Rename/order/deactivate with expected version; no hard delete |
| GET, POST `/branches/{b}/tables` | List/create table with scoped area, unique label, positive capacity, active flag |
| PATCH `/branches/{b}/tables/{id}` | Edit setup with expected version; excludes physical state |
| GET `/branches/{b}/hours` | Weekly schedule, dated overrides and schedule version |
| PATCH `/branches/{b}/hours` | Replace complete weekly schedule with expected version; atomic validation/save |
| POST `/branches/{b}/hours/exceptions` | Create unique local-date closure/replacement intervals |
| PATCH `/branches/{b}/hours/exceptions/{id}` | Change or deactivate dated override; expected version; no silent deletion |
| GET `/branches/{b}/booking-policies/current` | Owner-only current policy and immutable version ID |
| GET `/branches/{b}/booking-policies` | Owner-only bounded immutable policy history, newest version first |
| POST `/branches/{b}/booking-policies` | Owner supplies full new policy and `expected_current_version`; append and atomically select current |
| GET, POST `/branches/{b}/menu/categories` | Internal bounded listing/create; owner/manager |
| PATCH `/branches/{b}/menu/categories/{id}` | Edit/order/archive with expected version |
| GET, POST `/branches/{b}/menu/items` | Filtered bounded list/create; owner/manager |
| GET, PATCH `/branches/{b}/menu/items/{id}` | Scoped detail/update incl. price/availability/archive and expected version |

There is no DELETE endpoint. Archive is explicit `archived: true`; table/area deactivation uses `active: false`. Restore is an explicit update under the same version checks. POST create returns 201; successful PATCH returns 200 with authoritative saved DTO/version. Public DTOs omit organization UUIDs, internal table inventory, actor identifiers, policy internals and timestamps not useful to diners. Public menu identifiers may be opaque UUIDs but convey no write authorization.

Example item create: `{category_id, name, description, price_paise: 25000, currency: "INR", dietary_tags: ["vegetarian"], sort_order: 10, available: true}`. Scope is derived from route+actor; reject body `org_id`, `branch_id`, actor, audit or timestamp fields. Example update: `{expected_version: 3, price_paise: 27500}`. Example policy create: `{expected_current_version: 1, slot_minutes: 30, dining_minutes: 90, buffer_minutes: 15, hold_minutes: 10, book_ahead_days: 30, deposit_paise: 20000, currency: "INR", refund_cutoff_hours: 24, grace_minutes: 15}`. These examples are candidate values, not approved seed data.

Preserve error envelope `{code,message,correlation_id}`; add safe optional field paths/messages only if needed, never submitted input. Use 401 for no valid authenticated session; 404 for inaccessible branch/resource (including nested foreign IDs); 403 for a forbidden action within accessible scope or CSRF/Origin failure; 409 for duplicate normalized label/name, stale version or mismatched replay key; 422 for invalid input; retain 429 login throttling. Add specific safe codes such as `stale_version`, `duplicate_label`, `idempotency_conflict`. Match database conflicts to these codes without returning SQL detail.

Lists: staff `limit` default 50, maximum 100, nonnegative offset, deterministic sort order then ID; explicit archived filter. Public menu returns a complete bounded menu (recommended maximum 500 nonarchived items / 50 nonarchived categories per branch, enforced on writes under branch lock), with no silent truncation. Public exceptions are limited to today through the configured horizon, capped at 365 days. Search is bounded input, plain text, no arbitrary SQL/sort expressions.

### Transaction, concurrency and retry contract

Every staff mutation carries `Idempotency-Key` (client-generated opaque value, 1–128 safe characters), scoped to organization/branch, user and action/resource. Store canonical validated request hash and safe result in the same transaction as write and audit. Same key/payload returns the original result without duplicate row, policy version or audit event; changed payload returns 409. Authorization is rechecked before replay and cannot resurrect revoked access. Keep replay records for the M2 demo; do not introduce cleanup jobs or claim unbounded production suitability.

Updates use integer expected versions with atomic comparison/row locking, returning 409 for stale state. A successful replay is checked before expected-version failure. If the response was lost, keep the same key/payload for retry; after editing the form or resolving a conflict, generate a new key. Do not automatically replay arbitrary writes after CSRF/session errors.

Serialize per-branch configuration mutations on the branch row initially; this keeps category archive/item edits, schedule replacement, seed limits and policy version publication consistent at this small scale. Use a documented common lock order (session/auth state, branch, domain row, replay/event writes); unique constraints remain final protection. No external calls while locks are held. Recheck active parent/category/area under that transaction. This does not implement the M3 allocation locking algorithm.

## 6. Proposed schema and migration strategy

Use UUIDs, explicit organization/branch keys, UTC `timestamptz` creation/update fields and version integers on mutable records. Local service dates/times are explicit `date`/`time` columns interpreted using branch timezone, never server machine timezone. Use BIGINT paise with bounded nonnegative checks for money; M2 menu price is recommended strictly positive. Do not store calculated availability, future bookings or bill totals.

| Table/change | Main fields and database safeguards |
| --- | --- |
| Existing organizations | Preserve ID/name/active; name remains the approved brand identity in M2 |
| Existing branches | Preserve ID/org/slug/timezone/active; add version, schedule_version, timestamps and nullable profile fields: introduction, cuisine, address text, public phone/email; no branch activation/slug/timezone UI |
| `dining_areas` | org/branch/id, name, normalized_name, sort_order, active, version; branch-scoped normalized name uniqueness |
| `dining_tables` | org/branch/id, area_id, label/normalized_label, capacity, active, version; unique branch label, positive capacity; no operational physical_state yet |
| `service_hours` | org/branch/id, weekday 0–6, opens_at, closes_at; start < end, unique identical interval; parent branch schedule version serializes replacement |
| `service_date_exceptions` | org/branch/id, local_date, closed flag, active, version; one override identity per branch/date |
| `service_exception_intervals` | scoped exception FK, open/close times, start < end; no intervals for a closed override enforced by service transaction |
| `booking_policies` | org/branch/id, monotonically increasing version, all fields in policy example, actor/time; unique branch/version; checks for approved ranges; immutable after publication |
| Current policy reference | Branch nullable current_policy_id with composite scope FK; current version changes atomically; no current policy on unconfigured M1 branches until explicit seed/save |
| `menu_categories` | org/branch/id, name/normalized_name, sort_order, archived, version; unique normalized category name per branch |
| `menu_items` | org/branch/id, category_id, name/normalized_name, description, price_paise BIGINT, INR, available, archived, dietary_tags, sort_order, version; unique normalized item name per category |
| `audit_events` | org/branch/id, actor user, action, object type/id, minimal before/after JSON, correlation ID, server timestamp; append-only service, no edit/delete endpoint |
| Mutation replay records | org/branch/user/action/key unique, canonical request hash, status/safe result, created_at; no raw cookies/CSRF/passwords |
| Optional approved role change | Extend membership CHECK to owner/manager/kitchen only; do not alter existing membership role or grants |

Every branch-owned table has a composite FK `(org_id, branch_id)` to branches and a unique `(org_id, branch_id, id)` target where referenced. Table-to-area, item-to-category, exception-interval-to-exception and current-policy references use matching composite scope FKs; no cross-branch association even through direct SQL. Use restrictive deletes for referenced records. Names/labels are trimmed and case-normalized under a documented deterministic rule, with database checks for consistency. Reserve names/labels on archive to avoid ambiguous history; deliberate reuse would require later policy approval.

Indexes cover scoped list/order, table area, item category/archive/availability, exception date, policy version and event time. Service checks for overlapping weekly/exception intervals occur while holding branch lock; DB checks still reject invalid/duplicate intervals. No `btree_gist` or allocation exclusion extension is needed in M2. Audit is append-only through the application; this is not a claim that a database administrator cannot change history.

Recommended migration: one reviewed `0002_restaurant_configuration` forward revision after `0001_foundation`, split into smaller forward revisions only if review reveals a concrete need. Add nullable branch profile/current-policy fields and safe version backfills without inventing contact, hours, prices or policy data. Create new tables/constraints, then add the scoped current-policy FK. Existing users, sessions, grants and IDs remain intact. Advance readiness to the known M2 head; do not accept arbitrary revision strings or disable the readiness test.

The separate, development-only `seed-configuration` CLI command should populate missing approved fictional records and a first policy under the existing branch. Use stable fixture identities and the same service validation/transaction rules. Reruns preserve changed rows, archived rows, policies, staff credentials and grants; conflicting existing identities report a conflict instead of guessing or overwriting. Migrations contain no business/menu seed. Existing `seed-dev` remains usable and does not implicitly grant manager access. Any manager account provisioning requires explicit CLI action/private password input after approval.

Migration verification must cover both empty schema → head and populated M1 → M2, preserving identities/session use. Exercise M2 → M1 → M2 only in generated disposable test schemas, with synthetic manager rows removed or downgrade refused explicitly before narrowing the role CHECK. Drop the current-policy FK before dropping policy tables. Downgrade destroys M2 configuration/history and is never the development recovery procedure. Existing-data corrections use reviewed forward fixes; do not reset volumes. Review generated SQL and constraints before any authorized local migration. Applying a migration to a non-disposable existing database remains an explicit owner-reviewed action.

## 7. Authentication, permissions and validation

Recommended permission matrix, **pending approval D1**:

| Action | Owner with branch grant | Manager with branch grant | Kitchen | Guest |
| --- | --- | --- | --- | --- |
| Browse published public information/menu | Yes | Yes | Yes | Yes |
| Own identity/logout | Yes | Yes | Yes | No authenticated identity |
| M1 owner access check | Yes | No | No | No |
| Edit public profile/contact | Yes | No | No | No |
| Internal menu CRUD/price/availability/archive | Yes | Yes | No | No |
| Areas/tables, weekly hours and dated exceptions | Yes | Yes | No | No |
| Read/publish booking policy | Yes | No | No | No |
| Branch/org lifecycle, timezone/slug, staff/role administration | No M2 endpoint | No | No | No |

Recheck active session, user, organization, membership, branch and grant on protected requests, including replay. Get organization from the authorized branch rather than trust request body. Scope every nested resource query by org+branch+ID before role-specific action. Frontend navigation mirrors permissions but never substitutes for backend checks. No new permissions over payments/reports are implied by the new manager role; future endpoints must use explicit action permissions, not a generic “manager can do everything.”

Retain HttpOnly/SameSite cookie, secure-cookie rules, session expiry/rotation/revocation, generic login failures, persistent throttles and safe logging. Require exact configured Origin and session-bound CSRF for POST/PATCH, including idempotent replays. Private responses stay no-store. Public DTOs are independently defined rather than serializing ORM records. Do not introduce CORS credentials/local-storage tokens or weaken test isolation.

Recommended technical validation bounds (approve with the proposal; business numbers below remain section 12 decisions): names 1–100 trimmed characters; table labels 1–40; descriptions/introduction/address at most 1,000; search at most 100; sort order 0–10,000; table capacity 1–20; price 1–10,000,000 paise; public phone at most 32 and email 254 characters. Reject extra fields, booleans masquerading as integers, fractional paise, NaN, negative values and unsafe control characters. Phone/email are informational, not verified contacts. Render all copy as escaped text, with no HTML/Markdown injection or arbitrary remote image URLs.

Policy bounds: slot 15 or 30 minutes; dining 15–240; buffer 0–120; hold 1–30; horizon 1–365 days; deposit 0–10,000,000 paise; cutoff 0–168 hours; grace 0–60 minutes. Validate required fields, integer types and internally usable service windows; preserve the inclusive cutoff semantic as a fixed approved rule rather than an editable ambiguous phrase. Zero deposit is representable but not an authorization to skip future payment requirements; M3/M4 must implement the approved policy explicitly. INR only. These are demo guardrails, not claims about all restaurants.

## 8. Business rules and edge cases

- **Single location:** no create/delete branch endpoint or selector. Public resolution is constrained to the seeded branch and its active organization. Duplicate slugs in another test organization cannot leak it or make routing ambiguous.
- **Hours:** recurring weekly intervals may be split; a closed weekday has no intervals. Reject duplicates/overlap, zero/reversed ranges and overnight intervals in the recommended M2 scope. Adjacent intervals may touch and are treated as continuous service when evaluating a future full interval. A dated override replaces that local day's entire weekly schedule; closed override wins. Removing an override means explicit deactivation and fallback to weekly hours, with audit.
- **Closing-time interpretation:** recommend in future M3 that dining plus reset fit within one continuous effective service block, following ARCHITECTURE section 4. Thus 90+15 minutes cannot start at 14:00 before a 15:00 close. M2 stores/displays settings only; slot search/tests begin in M3. Approval is needed because allowing reset after closing admits later reservations.
- **Timezone:** keep approved Asia/Kolkata read-only. Store policy publication in UTC and schedules in local date/time. Do not derive local dates from the browser/server OS timezone. General overnight/DST scheduling can be approved later without claiming M2 supports it.
- **Tables:** positive capacity, explicit active area/table eligibility. Deactivating an area with active tables returns 409 and requires individual table deactivation/reassignment first. Reactivating a table requires an active area. No combinations, area capacity pooling, timed table blocks or “available now” state. M3/M5 must add protection for existing allocations/sessions before allowing configuration to affect them.
- **Menu:** distinguish archived from temporarily unavailable. Archive category only after all its items are archived or moved, otherwise 409; this avoids a hidden bulk cascade. Restoring an item requires an unarchived category. Public visibility requires active published branch/org, unarchived category and item. `available: false` remains visible but labelled. Sorting uses sort_order then stable ID. Duplicate names/labels are normalized and scoped, and conflicts are safe 409 responses.
- **Price:** staff enters rupees as a decimal string, converted exactly to integer paise (at most two fractional digits); API accepts integer paise only. Backend validates and returns the authoritative saved amount. No automatic tax/service-charge rule, discounts or currency conversion. Label demo prices without asserting GST treatment; production tax/legal treatment is unresolved.
- **Dietary information:** restaurant-supplied allowlisted tags only (recommended vegetarian, vegan, contains-egg); no inferred allergens or “allergen-free” guarantee. Show “Speak to staff about allergies.” Freeform descriptions must not be treated as verified safety claims.
- **Policy:** append a new version on a real change, retain prior immutable versions; same values can return current as a no-op rather than duplicate versions. No backdated or scheduled policy activation in M2. Future reservations must store version reference and full applicable snapshot; old bookings must never read only the current policy. Do not build reservation tables as a shortcut to test this now.
- **Snapshots:** mutable catalog IDs/prices are inputs for future new orders. M6 must copy name, price, currency, modifiers and applicable tax rules into immutable order lines; M7 bills must use snapshots. M2 tests can prove catalog edits/history, but cannot prove O02/I6 without implemented orders. Archive and restrictive references preserve that future path.
- **Failures:** validate all schedule/item/policy inputs before committing; invalid multi-row updates roll back completely. A replay or double click produces one record/version/event. A price edit racing with archive sees serialized state or stale-version conflict. No optimistic UI claim of saved state before the server confirms.
- **Unconfigured data:** existing M1 branches can lack profile/hours/policy. Staff gets an actionable unconfigured state, public schedule says hours not configured, and menu can be empty. Never invent service hours or prices as fallback data. A database/API failure shows an error/retry, not an empty successful menu or cached success.

## 9. Implementation sequence after approval

Each slice includes its checks; stop on unresolved conflict or regression. Approval of this proposal does not authorize M3 or remote actions.

1. **Record decisions and contracts.** Confirm D1–D10, exact synthetic seed manifest and any exceptions. Reinspect working tree and local baseline. Update architecture/design contracts to match approved M2 scope; no unrelated document rewrites.
2. **Schema and safe upgrade.** Implement new ORM models and forward migration; retain M1 revision. Register metadata and adjust readiness head. Review SQL; run empty and populated M1-upgrade fixtures in real disposable PostgreSQL schemas. Prove identity/session/grant preservation before building UI.
3. **Scoped commands/security.** Add approved role CHECK/provisioning and reusable permission checks, transactional replay and minimal audit writer. Test direct scope constraints, CSRF/Origin, role denials, atomic retries and stale-version races.
4. **Restaurant setup slice.** Add branch/profile, area/table, weekly/dated schedule and owner policy services/routes. Add the explicit non-overwriting configuration seed, with approved fictional manifest and private manager provisioning if chosen. Test persistence, validation, partial rollback and policy history.
5. **Menu slice.** Add category/item services, ordering, availability/archive, public DTOs and endpoints. Test public filtering, exact prices, parent-state conflicts and cross-scope category injection.
6. **Frontend transport and staff UI.** Extend only PATCH/key forwarding and typed mutation handling, then settings/menu pages. Keep identity/logout/owner check working. Verify form validation, recovery, conflicts and permission-specific UI against the real API.
7. **Public site slice.** Add menu/location pages and API-backed home summaries, retain approved identity/artwork/accessibility. Remove obsolete M1-only descriptions without implying reservations/payments work. Validate API failure, unconfigured and empty states.
8. **Full verification and review.** Run all existing M1 and new M2 checks, production frontend build and real browser scenarios at three sizes. Review diff for cross-scope FKs/queries, races, replay duplication, migrations, secrets and unapproved scope. Update README/architecture/design/acceptance and STATUS only with actual behavior/commands/results; present demo and limitations to owner. Do not commit/push/deploy or begin M3.

Expected changed paths: new organization/catalog/floor schemas/services/routes/models, narrow identity/core/audit additions, `main.py`, `cli.py`, Alembic environment/new revision, backend tests, frontend routes/components/features/API helpers/proxy, browser fixture/spec files and documentation. CI should continue running the same full gates; change only fixture/milestone naming where necessary. Existing manifests/lockfiles should remain unchanged unless an unforeseen, separately explained need is approved.

## 10. Verification plan (not executed)

### Unit tests

Test pure normalization, bounds/extra-field rejection, exact rupee-to-paise cases (₹250.00 → 25000, ₹0.10 → 10), no rounding of three-decimal input, policy validation, weekly/exception interval ordering/overlap and closed-day representation. Test effective dated schedule precedence/local dates and deterministic public ordering/projection. Retain M1 public-info/liveness tests without requiring a database. Use real services/integration tests for persistence/auth rather than unit mocks that only mirror implementation.

### Real PostgreSQL integration tests

| ID | Behavior / evidence |
| --- | --- |
| M2-I01 | Upgrade empty and populated M1 schemas; metadata check; M2 downgrade/reapply in disposable schema; original identity/session/grant records preserved |
| M2-I02 | Every new internal endpoint denies guest/kitchen, manager policy/profile changes and ungranted sibling/foreign org branches; direct nested-ID reads/writes cannot escape scope |
| M2-I03 | PostgreSQL rejects cross-scope area/table, category/item, exception intervals and current policy references; scope CHECK/unique constraints exercised directly |
| M2-I04 | Missing/wrong CSRF and Origin reject POST/PATCH; expired/revoked users/sessions/memberships/grants/org/branch denied; authorization checked on replay |
| M2-I05 | Create/edit/reload/deactivate/archive/restore persist; normalized duplicate names/labels conflict; archived names reserved; no hidden hard deletion |
| M2-I06 | Invalid price/capacity/policy/extra fields rejected; multi-row hours mutation invalidates all writes; no partial schedule or audit/replay record committed |
| M2-I07 | Weekly splits/closed days/dated overrides persist and effective precedence matches rule; reversed/overlap/overnight rejected; adjacent intervals and timezone boundary covered |
| M2-I08 | New policy becomes current once, old version unchanged; replay/no-op behavior and expected-current conflict; no reservation/payment side effects |
| M2-I09 | Two separate synchronized DB connections edit same version: one save, one 409; competing same-key creates yield one resource and one audit event; mismatched key payload conflicts |
| M2-I10 | Concurrent category archive/item create and area deactivation/table activation cannot commit invalid parent/child state; competing limit checks cannot exceed configured bounds |
| M2-I11 | Public output omits archived records, internal staff/scope/table/policy metadata; unavailable dishes retained; inactive/unconfigured branches and duplicate external-org slug cannot expose data |
| M2-I12 | Seed rerun preserves edited profile/menu/policy, archived records, existing credentials/grants and IDs; production refusal; existing seed-dev remains idempotent |
| M2-I13 | Minimal audit has correct actor/scope/change/correlation/time, one event per committed logical mutation; failures roll back; no token/password leakage |
| M2-I14 | All existing M1 authentication, throttling race, readiness, migration and scope tests continue passing, with only legitimate expected-head/content assertions updated |

Use generated synthetic extra branch/org records to exercise isolation even though the UI has one branch. Keep localhost `tableflow_test` and distinct-database refusal guards unchanged; never SQLite or development fixtures. Tests must fail rather than skip when PostgreSQL is missing. Run race tests with independent connections and synchronization barriers, not sequential requests labelled concurrent.

### Browser/end-to-end tests

Use the production frontend and real API/PostgreSQL test schema, synthetic private credentials, existing three Chromium viewports (1440×1000, 820×1180, 390×844) and disabled login traces. Test:

1. Existing M1 keyboard login/logout, protected redirect, owner check, kitchen denial, refresh persistence, failure/retry and overflow assertions remain meaningful.
2. Guest navigates home/menu/location, browses/categories/search, sees exact INR prices, supplied labels, weekly/dated hours and unavailability; archived records absent and no working reservation/payment CTA.
3. Owner creates category/item, changes price and availability, reloads and sees the change publicly in a separate guest context; archive/restore and invalid input show correct results.
4. Owner edits table/capacity and hours, then reloads; owner saves policy version and sees retained history/current identity through API assertions. No booking created.
5. If manager approved: manager edits menu/table/hours, but policy/profile writes and owner access check are denied by real backend. Kitchen cannot reach editors via direct route or API.
6. Two staff contexts load the same version; first saves, second sees a conflict without losing entered values. Retrying a lost-response mutation uses the same key with one database effect.
7. API/network outage and unconfigured/empty menu are visibly different; retry recovers, save failure never reports success. Only explicit outage/response-loss cases intercept traffic; normal workflow tests use real services.
8. Labels, tab order, keyboard submit, dialog focus return, text+color states and no page overflow; visually inspect synthetic screenshots at all three sizes. State limits of this smoke coverage without claiming full accessibility certification.

Browser specs share one fixture schema today, so create unique records per test and restore deliberate changes or isolate fixture setup for M2 cases; tests must not rely on viewport execution order or contaminate M1 data/assertions.

### Commands and evidence gate

After implementation approval, use the existing pinned tool environment from README. No installation is part of this proposal. If setup is missing later, report it before changing dependencies. Planned checks from repository root:

```text
uv run --frozen --project backend ruff check backend scripts
uv run --frozen --project backend ruff format --check backend scripts
uv run --frozen --project backend mypy --config-file backend/pyproject.toml backend/app
uv run --frozen --project backend pytest backend/tests/unit
docker compose --profile test up -d --wait db-test
uv run --frozen --project backend pytest backend/tests/integration
npm.cmd --prefix frontend run lint
npm.cmd --prefix frontend run typecheck
npm.cmd --prefix frontend run build
npm.cmd --prefix frontend run test:e2e
git diff --check
```

Migration upgrade/check/rollback/reapply first run through disposable-schema fixtures. The standard `uv run --frozen --project backend alembic -c backend/alembic.ini upgrade head` and `... check` must not be casually run against the root development URL: review the migration and explicitly identify/authorize the target before applying to existing development data. Browser binaries/setup use README commands only when needed and authorized, with pinned dependencies retained. Clean-source reproduction can follow the existing script after normal gates pass; it installs fresh dependencies and therefore is future implementation verification, not this planning task.

Record actual command, exit code/count, PostgreSQL target type (no credentials), screenshots, real versus intercepted cases, failures/resolutions and any checks blocked. Do not prefill passing counts. Locally configured CI does not prove a remote run; no push/remote workflow is authorized by M2 implementation approval alone.

## 11. Acceptance criteria and owner demo

M2 is ready for owner review only when these are demonstrated with implementation and evidence:

- One existing brand/branch, identity/grants/sessions and all meaningful M1 regression checks survive the upgrade.
- Public home/menu/location show persisted current data without login; no private metadata or archived content leaks, and unavailable items are labelled.
- Authorized staff can maintain allowed profile/setup/hours/menu fields through real UI/API; reload and independent guest reads prove persistence.
- Owner can publish a policy version without changing prior versions; no operational reservation/payment behavior is falsely claimed.
- Role, branch and organization isolation are tested on every new resource/action family, plus direct scoped FK tests.
- Invalid input, archived-parent conflicts, stale concurrent edits and duplicate/mismatched request keys cannot leave inconsistent or duplicate state.
- Non-overwriting synthetic seed works alongside M1 seed, with no default/shared passwords or credentials in artifacts.
- Reviewed forward migration passes empty/populated upgrade, metadata and disposable rollback/reapply checks; development data is preserved.
- Backend quality/unit/PostgreSQL tests, frontend lint/typecheck/build and browser checks pass, or blockers are reported with M2 explicitly incomplete.
- Mobile/tablet/desktop screenshots are inspected, keyboard workflows and recoverable states work, and README/STATUS describe only verified functionality.
- No out-of-scope workflows, new services/dependencies, real data, external integration, commit/push/deployment or M3 implementation is included without separate authorization.

Proposed demo after authorized implementation and reviewed local migration/seed:

1. Start local API/UI using README, preserving `.env` and volumes. Open `http://localhost:3000` and `/menu` as a guest; show one location, timezone, split hours and clear prototype limitations.
2. Sign in using privately provisioned owner credentials. In `/staff/settings`, show the existing branch and a table's configured capacity; change one value, save/reload. Show weekly lunch/dinner and add a synthetic dated closure.
3. Publish a new policy and show its new version plus immutable previous values; explain that booking/payment execution begins later.
4. In `/staff/menu`, create a uniquely named sample item at ₹250, then change it to ₹275 and temporarily unavailable. Refresh the independent guest page: ₹275 and unavailable appear. Archive it: it disappears publicly but remains in staff archive view.
5. Open two staff contexts to demonstrate a stale-edit conflict with preserved form input and one committed result.
6. Sign out, show protected redirect and kitchen denial. If approved, show manager menu edit and owner-policy denial. Explain that hidden links alone are not the security check.
7. Present actual test outputs, migration preservation evidence, synthetic screenshots and limitations. Leave demo configuration intact or restore via normal authorized edits, never DB reset/delete.

## 12. Unresolved decisions requiring owner approval

All entries below are **pending**, including values repeated from older product proposals. The owner may approve the proposal with specific substitutions. Approval of scope alone must not silently settle these business choices.

| ID | Decision and recommended default | Trade-off / alternative |
| --- | --- | --- |
| D1 | Add manager role now. Owner controls public profile and policy; owner/manager control tables, hours and full menu; kitchen has no configuration mutation. Keep M1 owner check owner-only. | Exercises realistic delegation and adds a role CHECK/provisioning/tests. Owner-only M2 is smaller but postpones manager workflow. Kitchen availability-only access is convenient but needs a separate restricted permission/API and resolves a source conflict differently. |
| D2 | Seed existing branch only; casual-dining cuisine description, explicitly fictional location/contact text with no working contact actions. Keep approved brand/timezone/slug. | Avoids misleading real contact/location details; less realistic than a fully invented address. Approve exact public copy/seed manifest before inserting it; no real restaurant data. |
| D3 | Two areas, Main Hall and Patio; 12 tables T01–T12, total 42 seats: four 2-tops, seven 4-tops, one 6-top. T01–T09 in Main Hall, T10–T12 in Patio; all initially active. One physical table per party later. | Matches illustrative scale and covers varied capacities; not an approved physical floor plan. Fewer tables simplify demo; combinations/large groups require later allocation work. |
| D4 | Weekly service daily 12:00–15:00 and 18:00–23:00, Asia/Kolkata; dated full closure/replacement supported; no overnight periods. Recommend dining+reset must finish by service close in M3. | Simple split-service model; stricter closing rule reduces last starts. Allowing reset after close/overnight service needs explicit semantics and more tests. |
| D5 | Policy seed: 30-minute slots, 90-minute dining, 15-minute reset, 10-minute hold, 30-day horizon, ₹200 per booking, full refund at least 24h before start inclusive, 15-minute arrival grace. Version changes apply to future bookings. | Familiar illustrative values and consistent with AGENTS defaults, but not real restaurant policy. Larger parties/per-person deposits/48h cutoff would change later availability/payment UX; no such logic in M2. |
| D6 | Store policy numeric fields/version now; leave late cancellation/no-show exception authority, restaurant cancellation, rescheduling, deposit overage and financial execution for explicit M3/M4/M7 approval. | Avoids inventing financial workflows under M2. Future defaults recommended in PRODUCT remain proposals; approving configuration does not authorize live payments/refunds or grant manager financial authority. |
| D7 | Basic menu: 3 categories (Starters, Mains, Beverages), 6 synthetic items (2 each), INR positive prices; paired prices ₹250, ₹500, ₹150 for demo arithmetic. Plain descriptions, supplied dietary tags, no modifiers/images/uploads this milestone. | Small deterministic seed supports future ₹1,800 scenario. Deferring optional modifiers/images narrows PRODUCT section 10's full menu vision; add them only if owner needs them now, with amended schema/UI/tests. Exact names/copy/tags need seed review. |
| D8 | Publicly retain temporarily unavailable dishes with labels; hide archived dishes/categories. Category archive requires items moved/archived first; area deactivation requires tables handled first; archived names remain reserved. | Preserves history and avoids silent cascades, but makes bulk cleanup slower. Hiding unavailable dishes or cascading archive is possible only with explicit altered behavior/tests. |
| D9 | No tax/fee/discount configuration or statutory tax wording in M2. Menu displays fictional INR prices with a demo notice; no claim of tax-inclusive/exclusive treatment. Defer tax category/modelling to approved billing design. | Keeps unknown tax treatment unimplemented. A declared zero-tax demo rule can be approved later; never infer GST settings or legal compliance. If tax categories must be editable now, owner must first define their meaning/rates. |
| D10 | Include minimal transactional configuration audit and mutation replay persistence now; full audit viewer/reports stay M8. Use technical bounds/limits in sections 5/7, optimistic versions, dated exceptions and explicit archive rules. | Adds two small persistence concerns and bounds, but prevents duplicate policy/history and lost edits. Deferral reduces initial code but leaves M2 retry/audit invariants unmet; it should be an explicit plan amendment rather than silent omission. |

Suggested approval format: “Approve M2 as proposed, including D1–D10, except [changes]. Approve the final fictional seed manifest before it is inserted. Implement M2 only; stop for review before commits or external actions.” If any row is deferred, implement only independent approved slices and keep dependent behavior unimplemented. Before existing-data migration, present its concrete reviewable SQL/target and preservation checks for approval.

## 13. This planning task's actual result

Read project instructions/documents and inspected existing M1 source/schema/API/tests and local Git state. Created this proposal only. No application code or other project documents were changed; no dependencies installed, services started, tests/migrations run, commits/pushes made or implementation begun. Documentation was checked for whitespace and scope after writing. M1 historical verification remains attributed to STATUS, and M2 implementation/results remain pending explicit owner approval.

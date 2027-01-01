# TableFlow — engineering design proposal

This is a pre-development HLD/LLD starting point, not an implemented system. Follow PRODUCT.md policies and DESIGN.md user journeys. Confirm the exact authentication library/strategy, migration approach and dependency versions in M1 before writing features.

## M1 implementation boundary (2026-12-31)

M0 baseline and M1 scope are approved. The foundation implements only public identity, protected staff identity, owner-only branch access checking, server-side sessions, CSRF, throttling and identity/scope persistence. The domains below remain proposals for later milestones. Current commands/evidence are in README.md and STATUS.md; exact selections are in [m1-dependencies.md](decisions/m1-dependencies.md).

Next.js forwards `/api/v1/*` through a server route that reads BACKEND_URL at request time, permits only GET/POST, limits forwarded mutation bodies to 8 KiB, forwards only required headers and disables caching. FastAPI enforces authorization independently. No CORS credentials or browser local-storage tokens are used. Secrets remain server-side.

StaffSession stores token/CSRF hashes, optional user ID, creation/expiry and revocation. Anonymous 15-minute sessions bind pre-login CSRF; login revokes the prior session and issues a new eight-hour authenticated session. GET `/api/v1/auth/csrf` rotates the session-bound CSRF token without extending session expiry. Unsafe requests require the exact configured Origin and token. The UI fetches a fresh CSRF token before each mutation; concurrent tabs may need to retry after token rotation.

Protected reads recheck active user, organization, membership, branch and explicit branch grant. Owner does not implicitly bypass branch grants. The role prototype includes owner/kitchen only; other roles require future migrations and approved workflows. Composite foreign keys on membership_branch enforce organization consistency in PostgreSQL.

Login attempts use hashed normalized-email and peer-address buckets, serialized by deterministic row-lock order. Counts commit even when authentication fails. Password hashing/verification is outside database locks. The local API forwarding server shares one peer-address bucket; deployment/client-IP design is deferred.

`0001_foundation` contains organizations, branches, users, memberships, membership_branch, staff_sessions and login_throttles only. The app never creates tables automatically. Readiness checks DB connectivity and the M1 revision; liveness is independent of DB. Expiry/revocation is enforced on access; physical cleanup/retention and full security audit operations are not implemented.

## 1. Stack and deployment shape

### Authorized M2 configuration implementation

See the [M2 implementation record](decisions/m2-restaurant-configuration-implemented.md) for current verification status. No booking-policy configuration is included; all policy entities/contracts in the future design below remain deferred to M3 and unapproved.

Configuration extends the existing modular monolith with catalog/floor setup models and a small shared configuration command service. Profiles and schedules are separate branch-owned aggregates so a populated M1 branch needs no invented data/backfill. Scoped composite FKs protect profile/menu/area/table/hour ownership. A reviewed forward revision `0002_configuration` adds these tables and the explicit `manager` membership role; existing users/sessions/grants and M1 revision remain intact. Readiness expects this new known head. No existing development data may be migrated until the owner separately approves its reviewed migration/target.

Weekly intervals use one bounded, versioned JSONB schedule aggregate; dated exceptions have unique branch/local-date rows with bounded JSONB interval arrays. This replaces the proposal's individual hours/exception-interval rows: a schedule is validated and replaced as a unit under the same branch lock, has no interval-ID consumer in M2 and needs no cross-interval FK. Pydantic enforces local minute precision, same-day intervals and no overlap; DB enforces branch/date/aggregate uniqueness, version positivity and JSON array/closed-override shape. This is not a DB exclusion guarantee for bookings; allocation constraints belong to M3.

Mutations lock session then branch, validate the current granted user/role/scope, check replay key/request hash and expected version, validate parent state, write resource/audit/replay in one transaction. Same-key/same-payload replay returns the saved result after current authorization; changed payload or stale edits return 409. No network call occurs under locks. Owner alone edits profile/contact; Owner/Manager manage menus/areas/tables/hours; Kitchen retains M1 access only. No implicit owner grant, generic role hierarchy bypass or staff administration API.

GET/POST/PATCH configuration contracts are rooted at `/api/v1/branches/{branch_id}`: `/settings`, `/hours`, `/hours/exceptions`, `/areas`, `/tables`, `/menu/categories`, `/menu/items`. Collections use bounded GET/POST; resources use scoped GET/PATCH. Settings/hours initialize via version-0 PATCH. No DELETE, policy, allocation, payment or operational floor endpoints. `/public/branches`, `/public/branches/{slug}` and `/public/branches/{slug}/menu` project safe data only for the existing configured fictional branch ID; other organizations' duplicate slugs cannot leak. The M1 static `/public/info` contract remains for compatibility/DB-independent connectivity checks.

Menu images are optional identifiers from a fixed local allowlist, with DB and API validation. No remote URL, upload or path traversal. Next forwarding adds PATCH and the selected Idempotency-Key header while retaining body/header/origin restrictions and no-store. Existing pinned packages/auth/test guards remain in use. Audit/replay cleanup and audit browsing are not implemented in M2.

- Frontend: a single Next.js/TypeScript app with public, staff and secure guest-management route groups; responsive UI. Keep server and client responsibilities clear.
- API: Python FastAPI with Pydantic models, SQLAlchemy 2 data access, Alembic migrations. Use one modular backend.
- Database: PostgreSQL, local Docker Compose. Separate dev/test/staging databases and secrets. Use real PostgreSQL for booking and financial concurrency tests.
- Jobs: durable database-backed inbox/outbox/job table, worker process plus periodic expiry/reconciliation. Initial UI polling; optionally SSE or WebSocket later.
- Payment: fake provider adapter and sandbox Razorpay implementation; never require real account or card details in tests.
- CI: Ruff, type checks where configured, Pytest, frontend lint/build, Playwright. Specify exact commands after scaffolding, and verify clean-clone setup.
- Deploy manually to a controlled staging target when authorized. Persistent DB, HTTPS, backups and migrations. No paid hosting commitment.

```mermaid
flowchart TD
 G[Public restaurant website] --> REST[FastAPI]
 S[Host waiter kitchen cashier owner UI] --> REST
 REST --> A[Auth and scope validation]
 A --> B[Catalog reservation floor ordering billing payment services]
 B --> DB[(PostgreSQL)]
 B --> P[Fake or test gateway]
 P --> I[Signed webhook inbox]
 I --> DB
 DB --> J[Worker: expiry, processing, reconciliation]
 J --> B
```

## 2. Module responsibility and repository layout

Proposed structure (the agent creates it during M1, not now):

```text
tableflow/
  AGENTS.md
  README.md
  STATUS.md
  docs/
  frontend/
    app/
      (public)/
      (guest)/
      (staff)/
    components/
    features/
    lib/
    tests/
  backend/
    app/
      main.py
      core/         # config, db, security, errors
      modules/
        identity/
        organization/
        catalog/
        reservations/
        floor/
        dining/
        orders/
        billing/
        payments/
        reporting/
        audit/
      jobs/
    migrations/
    tests/unit/
    tests/integration/
  compose.yaml
  .env.example
  .github/workflows/ci.yml
```

Routes parse requests, authorize and map errors. Service orchestrates business transactions. Repositories perform scoped reads/writes with supplied session. Define one clear ownership boundary per aggregate; avoid circular modules or huge 'utils' files. Cross-domain transaction is permitted inside a modular monolith, e.g. confirm booking + allocate capture; no distributed service fleet needed.

## 3. Logical data model

Use UUID IDs, created_at/updated_at where appropriate, UTC timestamptz, branch timezone for business calendar. Money in integer paise (BIGINT), INR initially. Currency/amount fields explicitly named. Use branch/organization-owned unique constraints and composite FKs or equivalent DB checks; never cross-scope association. Keep immutable snapshots separate from editable catalog/policies.

| Entity | Main fields and constraints |
| --- | --- |
| organizations | id, name, status; one fictional brand in MVP |
| branches | id, org_id, slug, name, timezone, contact, active |
| users | id, normalized_email, auth reference, active |
| memberships | org_id, user_id, role, status; unique pair; owner org-level |
| membership_branch | membership_id, branch_id; branch grants |
| dining_areas | id, branch_id, name, active |
| dining_tables | id, branch_id, area_id, label, capacity, active, physical_state, version |
| service_hours | branch_id, day_of_week, local open/close; split intervals; exceptions/closures separate |
| booking_policies | id, branch_id, version, slot_minutes, dining_minutes, buffer_minutes, hold_minutes, book_ahead_days, deposit_paise, refund_cutoff_hours, grace_minutes |
| guests | id, org_id, minimal contact fields as needed; no password for guest checkout |
| reservations | id, branch_id, guest_id, party_size, starts_at, duration, policy_version/ref + snapshot, source, state, hold_expires_at, cancelled_at, cancellation_reason, unique public ref |
| table_allocations | id, branch_id, table_id, reservation_id OR session/block ref, starts_at, ends_at, active, kind, released_at |
| guest_links | id, reservation or bill ref, purpose, token_hash, expires_at, revoked_at |
| dining_sessions | id, branch_id, table_id, reservation_id nullable, opened_at, expected_end, closed_at, status, version |
| menu_categories | id, branch_id, name, sort_order, active |
| menu_items | id, branch_id, category_id, name, description, price_paise, availability, tax rule ref |
| modifier_options | id, menu_item_id, name, additional_paise, active |
| orders | id, branch_id, session_id, order_no, created_by, state, created_at |
| order_lines | id, order_id, menu_item_id, name_snapshot, item_price_paise, qty, modifiers_snapshot, notes, state |
| kitchen_tickets | id, branch_id, order_id, ticket_no, state, sent_at, acknowledged_at, ready_at |
| bills | id, branch_id, session_id, bill_no, version, subtotal, discounts, tax, total_paise, currency, state, finalized_at |
| bill_lines | id, bill_id, order_line ref, quantity, name/price/discount/tax snapshots, total_paise |
| payment_attempts | id, branch_id, purpose, reservation or bill ref, provider/account_ref, order_ref, expected_amount_paise, currency, state, request_ref |
| payments | id, branch_id, attempt_id nullable, provider_account_ref, provider_payment_id or manual_ref, amount_paise, currency, method, captured_at |
| payment_allocations | id, payment_id, bill_id, amount_paise, kind (deposit/final/manual), reversal refs |
| refund_requests | id, branch_id, payment_id, reservation/bill ref, approved_amount_paise, reason, request_key, state, provider_refund_id, initiated_at, processed_at |
| receipt_documents | id, branch_id, bill or reservation ref, receipt_no, immutable snapshot, issued_at |
| credit_adjustments | id, branch_id, original_bill_id/order_line/payment allocation ref, amount, reason, approved_by |
| cash_shifts | id, branch_id, cashier_id, opening_float_paise, counted_close_paise, state |
| idempotency | actor/scope + action + key unique, request hash, result ref and state |
| webhook_inbox | provider_account + event_id unique, signature_checked, event_type, entity_ref, state, safe durable data |
| jobs | id, type, unique logical key, state, attempts, next_attempt_at, last_error |
| audit_events | org/branch, actor_id/type, object_type/id, action, before/after minimum, at, request_id |

Define constraints: positive table capacity/party/line qty, valid interval start < end, unique bill/ref/receipt numbers scoped to branch, unique provider account+payment ID, account+refund ID and event ID. Unique open session per reservation/table; enforce under lock + constraints. Mutable state only through service commands. Use index (branch_id, start, state), allocation interval index, (branch_id, bill_no), (branch_id, day/finalized_at), (branch_id, session_id), and job processing state/time. Verify query plans before optimizing.

Use count-based occupancy for dashboard as table occupancy time / table available service time (define denominator and unavailable table blocks). Date filters should use UTC bounds derived from branch local day. Data retention/real tax rules are outside demo; minimize PII.

```mermaid
erDiagram
 ORGANIZATION ||--o{ BRANCH : owns
 BRANCH ||--o{ DINING_TABLE : contains
 BRANCH ||--o{ RESERVATION : receives
 GUEST ||--o{ RESERVATION : makes
 RESERVATION ||--o{ TABLE_ALLOCATION : holds
 DINING_TABLE ||--o{ TABLE_ALLOCATION : assigned
 RESERVATION o|--o| DINING_SESSION : seats
 DINING_SESSION ||--o{ ORDER : contains
 ORDER ||--|{ ORDER_LINE : contains
 MENU_ITEM ||--o{ ORDER_LINE : snapshots
 ORDER ||--o{ KITCHEN_TICKET : creates
 DINING_SESSION ||--o{ BILL : bills
 BILL ||--|{ BILL_LINE : includes
 RESERVATION ||--o{ PAYMENT_ATTEMPT : deposit
 BILL ||--o{ PAYMENT_ATTEMPT : checkout
 PAYMENT_ATTEMPT ||--o{ PAYMENT : verified
 PAYMENT ||--o{ PAYMENT_ALLOCATION : allocated
 BILL ||--o{ PAYMENT_ALLOCATION : settled
 PAYMENT ||--o{ REFUND_REQUEST : refunds
```

Diagram omits manual payments, scope FKs and audit links for clarity. BILL versions/credits require explicit current/issued/void markers, one current issued bill per session; do not produce multiple settled independent bills for same session.

## 4. Allocation invariants and transactions

MVP assigns only one physical table per party. Each allocation covers dining duration + cleaning buffer, half-open interval. Explicit active flags block overlapping intervals. Choose a PostgreSQL partial exclusion constraint using tstzrange + branch/table equality (requires checking btree_gist and migration); alternatively lock deterministic table rows and enforce overlap queries/insert within transaction for **every** allocation writer. If using exclusion constraint, catch conflict and retry alternative table. Use both row serialization and DB constraint where practical. Avoid time-dependent NOW() partial predicates; expired holds become inactive in committed worker/validated synchronous cleanup.

```text
create_hold(branch, party, start, idem_key):
  begin transaction, validate guest request and service rules
  claim idempotency key and reject mismatched reuse
  compute interval start..end incl buffer; ensure fits opening block
  get suitable active tables ordered by capacity then stable ID
  lock candidate table(s), recheck active overlap and session risks
  if none: rollback + return conflict/suggestions
  insert reservation HOLD with policy snapshot and expiry
  insert allocation active=true; store request result
  commit, return hold and allowed deposit
```

Concurrency: use lock order documented for reservations/table/allocation and financial records; don't mix ordering unpredictably. Expiry worker locks reservation and associated table/allocation using same pattern, checks current state/time, releases only active expired holds. Payment confirmation locks reservation/allocation and payment record. If hold was already expired or allocation lost, record captured payment and exception/refund intent rather than auto-confirming. Reconcile race with cancel by server timestamp and transaction state; cancellation must not erase captured money.

For check-in/seat, transfer or reuse allocation logically (no duplicate active overlapping blocks), link one open dining session, lock table and check reservation status. Walk-ins create allocation interval and session atomically. Physical occupancy past projected end must block seating and trigger alert; future confirmed allocations are not silently removed. If adjusting interval conflicts, leave current assignment and surface manager exception.

## 5. State machines

Reservation: HOLD -> CONFIRMED -> CHECKED_IN -> SEATED -> COMPLETED; HOLD -> EXPIRED/CANCELLED; CONFIRMED -> CANCELLED/NO_SHOW; CHECKED_IN -> CANCELLED only manager with financial/seat review. SEATED changes flow through dining session/bill, no simple reservation cancellation.

Allocation: ACTIVE -> RELEASED (terminal). Reservation expiry/cancel and active flag change atomic. If moving reservation, acquire replacement and release old within same transaction (on failure preserve old). Physical table state separate: AVAILABLE, OCCUPIED, DIRTY, BLOCKED, imminent reservation flag/display derived.

Payment attempt: CREATED -> ORDER_CREATED/PENDING -> AUTHORIZED (if relevant) -> CAPTURED; FAILED/EXPIRED/EXCEPTION alternative. Verified late capture may update money even if reservation expired; never regress capture from older event. Refund: REQUESTED -> SUBMITTED/PROCESSING -> REFUNDED or FAILED/EXCEPTION; repeated retries reconcile same intent; only verified terminal outcome affects net confirmed funds. Dining session OPEN -> CLOSING -> CLOSED, enforce one active session. Kitchen item/ticket DRAFT -> SENT -> ACKNOWLEDGED -> PREPARING -> READY -> SERVED; cancel/void with role and reason. Bill DRAFT -> ISSUED -> PAID (derived from verified allocations) -> CREDITED/VOID only via explicit reviewed adjustment. Keep receipt snapshot and payment/refund audit.

## 6. Payment design

GatewayPort methods: create_order(amount,currency,reference), fetch_order/payment, verify_checkout_response, verify_webhook(raw_bytes,headers), request_refund(payment_id,amount,reference), fetch_refund. Fake implementation controlled by tests for fail/pending/capture/late/duplicates/reordering. Sandbox adapter uses official docs, no secrets client side except public test key. Provider responses normalized to domain events.

1. Backend creates payment_attempt and reference under lock; commit. External create order outside lock. If uncertain, reconcile reference/provider before creating another. Do not assume all provider APIs share idempotency keys.
2. Link provider order ID in DB; return approved amount, public key/order info. Capture status only by verified provider data, not client claims.
3. Signed webhook: check signature against raw bytes and configured secret, match provider account/order/currency/expected amount. Unique event ID intake; process payment ID unique. Durable inbox allows fast 2xx acknowledgment only after verified durable intake. On retry, no duplicate side effect.
4. Post captured payment and correct reservation/deposit logic or bill allocation in one atomic transaction. Compare active hold/policy, require bound branch. Handle mismatch as exception, never drop verified money.
5. Cancellation computes policy snapshot cutoff in UTC from reservation start and release allocation; create refund intent/outbox once. Refund reserves amount under payment lock to prevent concurrent over-refund or deposit application. Request/fetch status outside transaction, provider-verified terminal event reconciles. If response uncertain, do not submit a new independent refund.
6. Eligible deposit application: remaining available deposit = captured deposit - refunded/reserved refunds - prior active allocations. Lock payment and bill; allocate once with unique logical key. Final online/manual payments allocate to outstanding bill under lock. If late overlapping capture causes overpayment, retain captured record and route excess refund/credit exception.

Amount due = issued net bill total - net confirmed allocated money (including deposit, less completed applied-payment reversals/refunds). Report positive outstanding separately from overpayment/refund liability; never floor signed discrepancies away. Bill sales total counts only issued net bill, not deposit receipts. Cash and collection timestamps separate. Snapshot all calculations. Receipt number allocation locked per branch, unique and immutable; reprints use same snapshot.

## 7. REST API outline (/api/v1)

Public or token-limited:
- GET /public/branches, /public/branches/{slug}/menu, /public/branches/{slug}/availability?date=..&party_size=..
- POST /public/reservations/holds (idempotency header + selected branch/time/party/contact)
- POST /public/reservations/{token}/checkout; POST /public/reservations/{token}/verify
- GET /public/reservations/{token}; POST /public/reservations/{token}/cancel
- GET /public/bills/{token}; POST /public/bills/{token}/checkout; POST /public/bills/{token}/verify

Authenticated staff:
- POST /auth/login; POST /auth/logout; GET /me
- GET/PATCH /branches/{branch_id}/settings; CRUD /areas, /tables, /menu/categories, /menu/items with scope
- GET /reservations, POST /reservations (staff phone/walk-in), POST /reservations/{id}/check-in, /seat, /cancel, /move, /no-show
- GET /floor?at=..; POST /sessions, /sessions/{id}/move, /sessions/{id}/close, POST /tables/{id}/reset
- POST /sessions/{id}/orders; POST /orders/{id}/send; GET /kitchen/tickets; POST /tickets/{id}/transition; GET /sessions/{id}/orders
- POST /sessions/{id}/bills; POST /bills/{id}/issue; POST /bills/{id}/deposit-allocations, /manual-payments, /payment-links, /credit-adjustments
- POST /payments/{id}/refunds; GET /refunds; GET /receipts/{id}
- GET /reports/sales, /reports/reservations, /reports/occupancy, /reports/collections; GET /audit-events
- POST /webhooks/razorpay/{account_ref} signed ingress (separate from staff auth)

Define OpenAPI schema and validate IDs, times, party size, money, reason fields. Bearer/secure cookie strategy chosen in M1; scope protected routes using authenticated membership and authorized branch, not trusted user body. Guest links hashed, revocable, expire by policy; don't leak token in referrers/logs. Webhooks authenticated by provider signature, separately rate-limited as appropriate. Use 404 for inaccessible IDs, 401 unauthenticated, 403 known permitted scope but unauthorized action, 409 overlap/state/idempotency clash, 422 validation, 429 rate limit. Response errors {code,message,correlation_id,field_errors?}. Pagination bounded and stable. Idempotency-Key for retryable mutations; same key+same hash return saved result; mismatch 409.

## 8. Security and performance

Least privilege roles, session protection, CSRF + secure cookies where applicable, strict CORS, rate limits on public availability/hold/payment, token hash/expiry, sanitized logs, no secret in git or agent prompts. Branch-scoped queries and tests, separate public DTOs. Server computes totals. Audit overrides. Use database transactions for durable state and safe migrations; no network calls in locks. Worker retry with backoff and bounded attempts, reconcile exceptions.

Track request latency/error rate, allocation conflicts, expiry backlog, webhook processing lag, payment/refund exception counts, ticket-to-ready, and backup status. Start with polling for live UI; if real-time events later, refetch on disconnect. Aim p95 < 500 ms for scoped core queries in a documented test workload, provider calls separate. No production performance claim without measurement.

## 9. Official references

[FastAPI](https://fastapi.tiangolo.com/tutorial/), [Next.js](https://nextjs.org/docs), [PostgreSQL locks](https://www.postgresql.org/docs/current/explicit-locking.html), [SQLAlchemy](https://docs.sqlalchemy.org/en/20/tutorial/), [Alembic](https://alembic.sqlalchemy.org/en/latest/), [Razorpay Web Checkout](https://razorpay.com/docs/payments/payment-gateway/web-integration/standard/integration-steps), [webhooks](https://razorpay.com/docs/webhooks), [payment API](https://razorpay.com/docs/api/payments).

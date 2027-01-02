# TableFlow — Restaurant Management System: Product Requirements & Complete Project Plan

**Product requirements, operating model and roadmap • Version 1.0 • 31 December 2026**

Working title: **TableFlow** (fictional portfolio project; restaurant brand shown in the prototype can be a separate fictional name).

> [!CALLOUT] 🍽️
>
> **The product:** a restaurant's own mobile-friendly customer website and a connected internal management application, from reservation to kitchen order, final bill, online payment and receipt. Start with one dine-in location for one hypothetical restaurant owner. Extend to the same owner's chain only after the single-location workflows work reliably. A multi-restaurant SaaS business and AI features are explicitly later stages.

This is a pre-development specification. It establishes what should be built, why, who uses it, how the operations fit together, and how we will know the product works. No real restaurant, customer, confirmed market demand or live payment arrangement is assumed. Proposed prices, timings, staffing and policies are illustrative defaults to discuss before live use, not facts about a real client.

**Reading guide:** Read sections 1–6 for the product and customer experience; sections 7–13 for detailed operations and business rules; sections 14–17 for engineering boundaries and phased development; sections 18–20 for evaluation, open decisions and the review verdict.

# 1. Project vision and client brief

## The fictional client

Imagine an independent casual-dining restaurant, with ambitions to open more locations under the same brand. It currently handles reservations by phone or messaging, checks a diary or spreadsheet for available tables, gives orders to the kitchen through paper tickets, generates bills at a counter, and manually reviews sales at the end of the day. The owner commissions a website and management system that connects these activities.

Illustrative restaurant: 12 tables seating 42 guests, a host/reception desk, two to four servers, kitchen team, manager/cashier and owner. Lunch 12–3 PM and dinner 6–11 PM. Typical booking duration 90 minutes plus 15 minutes for table reset. These are configurable demonstration data, not fixed product limitations.

The owner's brief is straightforward: let diners find the restaurant, browse its menu, reserve a table and pay a deposit online; let staff see every booking (including phone and walk-in), manage seating, send orders to the kitchen, prepare bills and collect payment; let management see up-to-date reports.

## What TableFlow is, and what it is not

- A **restaurant-branded website** for guests: no download, no universal booking marketplace, and initially no requirement to create an account just to reserve.
- An **internal restaurant management system** for host, servers, kitchen, cashier, manager and owner.
- One connected backend and data model, so that reservations, dining sessions, menu, orders, bills, deposits and payments remain consistent.
- Not a clone of a delivery marketplace, a food delivery network, a complete ERP/accounting suite or an AI chatbot app.
- Not an actual restaurant chain or deployed client site; this is a portfolio product built around a realistic fictitious client scenario.

## Product promise

A guest can reserve a table in minutes, know what they paid and how cancellation works, arrive and be seated without repeating information. The restaurant can run its dining floor from one source of truth and see the outcome of each transaction. Every affected business record remains consistent when someone retries, cancels, arrives late, changes an order or loses internet.

AI is a future enhancement, not an MVP dependency. If AI is completely removed, the product still serves guests and staff.

# 2. Users, motivations and responsibilities

| Persona | Main problem to solve |
| --- | --- |
| Guest / diner | Find a menu, choose a time, know availability and price, reserve and cancel easily |
| Host / receptionist | Know which tables are available; handle online, phone and walk-in bookings; avoid conflicts |
| Waiter / captain | Know assigned table; take orders, track progress and coordinate with kitchen |
| Kitchen staff | See clear order tickets, modifications and preparation priority |
| Cashier | Generate an accurate bill, apply eligible deposit, split/collect payment, send receipt |
| Manager | Manage shifts, tables, menu, availability, exceptions and refunds subject to permissions |
| Owner | See restaurant performance, configure policies, manage staff and permissions; later compare branches |
| Developer / admin | Maintain reliability, backups and system configuration without unnecessary guest data access |

These users need different views of the same operational state. A cook does not need access to guest phone numbers or revenue; a waiter does not need access to owner settings. A cashier can collect a payment but should not silently change past orders or override refunds. The owner may grant manager-level authority for explicit exceptions. Guest access is limited to their own reservation or dining session; never expose a list of other customers.

## A typical day

Before lunch, the host sees expected arrivals and today's availability. Manager marks a dish unavailable and blocks two tables for cleaning. A guest reserves for dinner. At 7:50 PM the host checks them in, opens a dining session and seats them. Server orders two starters and main dishes. Kitchen acknowledges, prepares, marks ready; server delivers, adds another item. Guest requests bill, cashier applies their deposit and collects the remainder. The table is marked dirty and then available after reset. That completed journey appears in the owner's closing report. Every handoff is visible because staff use connected modules, not separate spreadsheets.

# 3. Why build it? Market reality and portfolio value

The idea is not unprecedented. [Petpooja's POS](https://www.petpooja.com/poss/restaurant-billing-software) covers restaurant billing and related management; [OpenTable](https://www.opentable.com/restaurant-solutions/products/reservation-management/) connects reservations with floor operations and POS integrations; [Toast](https://pos.toasttab.com/restaurant-pos/) combines restaurant sales and operational tools. We must not market TableFlow as the first system with these features.

A portfolio does not have to invent an entire new industry. It can demonstrate unusually careful end-to-end engineering: a customer-facing checkout, accurate table availability, staff workflows, concurrent updates, auditable deposits and refunds, split tender and receipts. The real differentiator is **quality of implementation with measured results**, not a feature checklist.

Potential commercial angle to validate later: independent dine-in restaurants want their own brand-owned reservation experience connected to floor availability, no-show deposits and their bill workflow, without relying on disconnected manual processes. Existing providers may already meet that need. Before commercializing, observe staff at a few restaurants and ask them to demonstrate one phone booking, no-show, cancellation/refund and table turn. Find an actual repeated workaround; don't assume one exists.

Portfolio success comes first. After working software exists, business validation can decide whether to add more restaurants, integrations or a subscription product.

# 4. Product scope and release boundaries

## What must be complete in the single-location MVP

- Public restaurant website, menu, location/contact/opening hours and responsive reservation interface.
- A single location, configurable dining areas and tables (including capacities), opening hours and booking slots.
- Guest reservations with temporary holds, a nominal refundable deposit (test-mode online checkout), confirmation, self-service cancellation and refund status.
- Staff dashboard, phone bookings, walk-ins, live floor view, guest arrival, dining session and table reset.
- Menu categories, items, prices, availability and variants/modifiers where needed.
- Staff order-taking, kitchen order tickets, order status and serving.
- Final bill, deposit adjustment, manual collection record and test-mode online payment, printable/digital receipt, basic cancellation/refund and audit.
- Owner/manager reports, staff logins, authorization and audit trail.
- Seeded fictional data, tests for concurrency and financial correctness, usable deployed demo or recorded local demo.

## Later stages

| Stage | Expansion |
| --- | --- |
| MVP | One fictional restaurant location; two connected interfaces |
| Pilot-quality v1 | Reliable notifications, recovery, reporting/export, reconciliation, support, actual restaurant validation; optional QR ordering |
| Chain edition | The same owner adds new branches, location selector, branch roles, local configuration and consolidated reporting |
| SaaS | Separate independent restaurant businesses, isolated tenants, subscriptions and merchant onboarding |
| AI extension | Owner analytics assistant, demand/no-show insights and other validated enhancements |

MVP means a complete end-to-end dining journey, not that every module has every possible feature. Defer delivery marketplaces, delivery logistics, employee payroll, stock and recipe costing, loyalty, full accounting, regulated tax integrations, kitchen hardware, native mobile apps, advanced dynamic pricing and multi-branch configuration UI. Also defer AI, external reservation platforms and SaaS billing. The early schema includes a restaurant organization and branch identifiers even though only one branch is active, to make future expansion deliberate rather than requiring a rewrite.

No production merchant, live payments, third-party listings, or real customer communications are included until authorized and validated.

# 5. Customer-facing product: what a diner sees

## Website navigation

1. **Home:** fictional restaurant name, photography placeholders (owned/authorized assets when real), cuisine, opening hours, featured dishes, reserve call to action.
2. **Menu:** categories, details, dietary/availability labels, price, optional modifiers; the publicly displayed menu is synchronized with staff configuration. Inform guests to speak directly to staff about allergies; don't promise allergen-free food.
3. **Location:** branch address, map link, directions/contact and timing. One default location initially; later select among multiple branches.
4. **Reserve:** date, guest count, time, available slots, accessibility/special-request field, contact details, price/deposit/cancellation terms.
5. **Secure checkout:** payment summary and provider checkout, processing and failure state.
6. **Booking confirmation:** unique reservation reference, restaurant, date/time, guests, deposited amount, policy and manage/cancel link.
7. **Manage booking:** verified access to own reservation, status, change options if available, cancellation and refund tracking.
8. **Dine-in bill:** staff issues a restricted QR/link so the guest can verify the bill and pay in test mode. Optional self-order entry can come later after staff ordering is reliable.

No app installation required. Guests can open the restaurant's own domain through its website, Maps listing, Instagram, WhatsApp or a link sent by staff. The actual fictional demo does not require registering an external listing. A guest account is optional later for history; initially guest checkout is lower friction. Use a secure high-entropy link or contact verification for managing bookings, with expiry and revocation; simple booking numbers alone must not grant access.

## Booking form and expectations

| Step | Guest input / result |
| --- | --- |
| Choose location | Default single branch |
| Choose time | Date, preferred slot, guests |
| Check availability | Only currently available slots; no table guarantee until confirmed |
| Contact details | Name, verified or confirmable phone/email, special requests (optional) |
| Review terms | Deposit, total due now, cancellation deadline, duration, arrival grace |
| Checkout | Verified outcome; retry or pending if failed/incomplete |
| Confirmation | Reservation reference, manage link, deposit receipt |

Show sold-out times and alternative slots instead of dead ends. Offer host assistance for parties too large for available table capacity. Do not display a specific table number as a guaranteed seating promise unless that is an explicit option. Communicate accessibility accommodations as requests needing confirmation, not guarantees.

A guest should never pay without seeing the restaurant, reservation time, exact amount, cancellation/refund policy and terms before confirming. On mobile, checkout and managing a reservation must work without horizontal scroll or a complicated sign-up process.

# 6. Reservation policy and the complete guest journey

**M2 owner amendment (2027-01-01):** Entire booking-policy configuration and execution are deferred to M3 or the applicable later milestone. The illustrative deposit, cutoff, dining duration, buffer, hold and grace values below remain unapproved. M2 creates no policy tables, references, APIs, settings UI, seed or associated acceptance tests. See the separate M2 implementation record for approved configuration scope.

**M3 owner approval (2027-01-02)** establishes the separate local no-payment demonstration. Juniper Table uses the existing Asia/Kolkata schedule, one table for 1–6 guests, 30-minute starts and lead time, a 30-day horizon, 90 minutes of dining plus 15 minutes of reset, a 10-minute hold, and 15 minutes of arrival grace before a manual no-show. Owner publication activates policy. See the [M3 implementation record](decisions/m3-table-reservations-implemented.md). The financial examples below are still proposals for a later milestone.

## Proposed demo configuration (not final restaurant policy)

| Policy | Illustrative default |
| --- | --- |
| Slot granularity | 15 or 30 minute configurable intervals (demo 30) |
| Dining duration | 90 minutes for standard party |
| Reset buffer | 15 minutes between reservations |
| Payment hold | 10 minutes while checking out |
| Reservation deposit | ₹200 per booking, configurable |
| Full refund cutoff | Cancel at least 24 hours before start, inclusive |
| Late cancellation/no-show | No automatic refund; manager may approve exception |
| Late arrival grace | 15 minutes after scheduled start |
| Booking horizon | Up to 30 days ahead |
| Changes | Initially cancel/rebook or staff-assisted change; no unsafe overwrite |

24 hours here means **24 hours before the reservation starts**, not 24 hours after the reservation was created. A real restaurant may use 48 hours, a per-person deposit, different dining durations, different large-party rules, or waive deposits. Capture the applicable policy version on the booking so future settings changes cannot silently change an existing reservation's terms. Display date, time, timezone and explicit cutoff before checkout.

## Worked example

Guest reserves for four at Saturday 8 PM. One 4-seat table is available for 8:00–9:30 PM plus reset to 9:45 PM. The guest sees the ₹200 deposit and cancellation deadline Friday 8 PM local time, and agrees. The server holds a table until a 10-minute deadline while payment is pending.

- If verified ₹200 is captured before the hold expires, the reservation is confirmed and table remains allocated for that period.
- If payment fails or guest abandons checkout, hold expires and capacity returns to availability. A retry requires a valid active hold.
- If payment capture arrives late after the table is released, do not automatically confirm or double-book. Mark payment as captured but reservation unconfirmed, then reconcile: if an atomic reallocation is still available under the disclosed terms, direct the guest to confirm with suitable policy; recommended MVP default is refund the late/unallocated capture and show clear status.
- If cancelled on Friday at 7 PM, it is eligible for a full ₹200 refund. Release table in the cancellation transaction; initiate financial refund separately and display it as pending until provider verifies processed.
- If cancelled on Friday at 9 PM, the proposed policy allows late cancellation but no automatic refund. Staff sees a reason and can review exception. Never hide a fee or imply a nonrefundable deposit before explaining terms.
- If the guest arrives and eats, the ₹200 can be applied exactly once to the final bill.

Do not misrepresent the reservation as paid/confirmed simply because the customer sees a provider success screen. A reservation and the payment each have their own status.

# 7. Table availability and seating: the hardest reservation problem

A single time slot is not enough to represent dining availability. A booking occupies a table for a time interval; table combinations, party size, cleaning time and opening hours matter.

## Table model and allocation

The manager sets restaurant areas (main hall, patio), individual tables, capacities, active/inactive status and opening/service blocks. In MVP, assign parties to one eligible physical table; a 2-person party may use a 4-top if no better table is free. Prioritize smallest suitable table, then deterministic table order. Manual reassignment is allowed only after validating the new time interval and availability.

For future optimization, allow explicitly approved table combinations for large groups; prevent each physical table in a combination from being allocated independently. A party too large for any MVP table should see “contact restaurant” rather than an invalid booking.

Use a half-open interval [start, end) including reset buffer. A 90-minute booking at 8 PM with 15-minute buffer occupies 8:00–9:45. A new booking can begin at 9:45, not 9:30. Availability checks consider confirmed reservations, active holds, staff blocks, current dining sessions and rules. A released/cancelled allocation doesn't block future availability. Store walk-ins with an estimated end and warn staff when an occupied table risks overrunning a later booking.

## Real-time concurrency scenario

Two guests find the last 4-seat table at 8 PM in their browser. Both click reserve simultaneously. One server transaction may reserve the time interval; the other must return a conflict and show alternatives. Do not let them both pay for the same time interval.

A PostgreSQL range/exclusion constraint with branch and table keys or a correctly serialized allocation transaction (lock a per-table allocation record, recheck overlaps, insert, commit) protects availability. Choose one well-tested approach; frontend availability is only advisory. Hold expiration and late payments must be handled with the same atomic state rules. Do not leave database locks open during payment gateway calls.

```mermaid
flowchart TD
 A[Guest or host selects party and time] --> B[Check branch hours, capacity, overlapping allocations]
 B --> C{Suitable table available?}
 C -- No --> D[Show alternatives or join waitlist]
 C -- Yes --> E[Atomic hold with expiry]
 E --> F[Online checkout or permitted staff booking]
 F --> G{Verified payment or authorized no-deposit booking?}
 G -- Yes --> H[Confirm allocation]
 G -- No or expired --> I[Release hold and reconcile any late capture]
 H --> J[Guest arrives and is seated]
 J --> K[Dining session, order, bill]
 K --> L[Depart, reset table]
 L --> M[Table available again]
```

## Reservation lifecycle

- HOLD: temporary capacity allocation; expires automatically.
- CONFIRMED: guest has satisfied policy, or staff created a permissioned no-deposit booking.
- CHECKED_IN: guest arrived; not necessarily seated yet.
- SEATED: one open dining session with assigned table.
- COMPLETED: guest departed, session complete.
- CANCELLED: reason and cancellation timestamp retained; refund determined separately.
- NO_SHOW: after grace and staff confirmation; allocation released as policy allows.
- EXPIRED: unpaid hold no longer valid; never revive silently after capture.

Use state transition validation. Keep current floor status separate from future booking schedule: a dirty table may be physically unavailable now but bookable later. A refund status must not become a substitute for a booking status.

## Host dashboard

Today's bookings in chronological order, date/search/party filters, confirmed/late/arrived markers, floor map with color plus text, capacity, open sessions, next booking on each table. Host can create phone bookings, check in guests, move an eligible reservation, create walk-ins, release abandoned holds only according to policy, record cancellations and mark no-show with audit reason. When unavailable, suggest alternate seating/time. No external calendar/delivery integration required for the demo.

# 8. Deposits, payments, cancellation and refunds

## Financial model

The MVP supports two kinds of restaurant payment: reservation deposit (before arrival), and payment of remaining balance (at dining bill). They should be recorded as separate verified transactions. For the portfolio, all gateway transactions use fake or sandbox payments; cash/manual is a test record of money received, not a real transfer.

Suggested provider: [Razorpay Web Standard Checkout](https://razorpay.com/docs/payments/payment-gateway/web-integration/standard/integration-steps). A backend creates the provider order and verifies the payment result. [Webhooks](https://razorpay.com/docs/webhooks) deliver asynchronous status events. Actual account, payment methods, fees, refund capabilities and live approval must be checked during implementation; no real keys or live payments are needed.

### Reservation checkout requirements

1. Store reservation hold, expected amount in paise, currency and expiry on server.
2. Create one payment attempt and provider order for the approved amount; no external network calls under database allocation locks.
3. Show provider checkout; verify backend-stored order, response signature, provider account, currency and amount. Post only verified capture as received money.
4. Deduplicate provider event ID and payment ID independently, validate signed webhook against raw body and handle out-of-order events safely. Request retries should not cause duplicate charges or bookings.
5. Confirm an active allocation only once, within an atomic business transaction. For ambiguous order creation or a capture after expiration/cancellation, reconcile provider status and record an exception; never drop a real payment.
6. Return pending to browser when verification is not finished and let guest refresh/manage booking. A worker checks unresolved events and attempts.
7. Log relevant state transitions without card numbers, credentials or unnecessary customer PII. Provider handles payment details.

### Cancellation and refund process

Cancel reservation and release capacity atomically, record cancellation time and policy version, calculate eligibility from server time. If payment captured and eligible, create a unique refund request associated with the original payment. Initiate refund through provider outside DB lock. The provider may accept a refund request before it completes, so show Requested, Processing, Refunded or Failed/Needs help as distinct states. Verify via signed events or provider fetch. Failed/uncertain responses go to an exception queue, not a second unverified request. Never claim instant settlement.

The manager may make a documented exception for late cancellation/no-show. Restaurant-initiated cancellation should default to full refund of unapplied deposit, regardless of guest cutoff. Amount refunded cannot exceed captured minus prior completed or reserved refunds and applied deposits. Refund policy and legal requirements must be approved by a real operator before launch.

## Deposit applied to final bill (example)

| Line | Amount |
| --- | ---: |
| Food and beverage total | ₹1,800 |
| Illustrative tax/other approved fees | ₹0 |
| Final bill | ₹1,800 |
| Previously captured eligible deposit | −₹200 |
| Remaining amount to collect | **₹1,600** |

The restaurant's sales total is ₹1,800. The ₹200 deposit plus ₹1,600 final payment equals ₹1,800 collected (possibly on different dates). Deposit is not additional sales revenue. No double count. If eligible deposit exceeds bill (e.g. ₹150 bill against ₹200 deposit), the remaining ₹50 must be tracked as refundable or otherwise handled under a disclosed approved policy; MVP recommends refund and audit. Restaurant-initiated cancellation before dining cannot leave an applied deposit behind. If a deposit is disputed or reversed, open financial exception and recompute collected/remaining amounts without erasing history.

A test receipt for deposit acknowledges reservation payment; a final invoice/receipt identifies food charges, deposit applied, taxes if configured, payments, outstanding/change or refund. Clearly mark demo receipts as simulated; production tax treatment, numbering, invoice format and consumer refund policies require qualified local review.

## Demo payment test matrix

- Two simultaneous guests try to reserve the last table; only one gets the hold and can proceed.
- Payment succeeds but browser closes: server verifies and confirms exactly once.
- Invalid signature or wrong amount: no confirmation and flagged reconciliation.
- Verified late capture after expire/cancel: no double booking; refund/exception tracked.
- Duplicate and reordered events: no duplicate payment, allocation or refund.
- Cancel 24 hours and 1 minute before, exactly 24 hours before, 23 hours 59 minutes before: eligible, eligible, late respectively.
- Full refund initiated then provider fails: show failure and actionable exception; no fake success.
- Deposit applied to bill once, then checkout refresh: amount still correct; no duplicate collection.
- Manual/online split receipt: bill only marked paid once total verified net allocations equal final bill.
- Refunded deposit cannot be used toward the bill; refund in progress blocks allocation until resolved.

# 9. Restaurant operations: floor, order-taking and kitchen

## Physical table states

AVAILABLE, RESERVED_FOR_IMMINENT_ARRIVAL, OCCUPIED, DIRTY, BLOCKED. Future allocations are represented separately; "Reserved at 8 PM" doesn't mean a 5 PM table is occupied if sufficient dining/reset time remains. Floor view displays the next booking, seated duration and alerts. The host, not an AI agent, decides when to seat people and handle overruns.

When host checks in a booking, create one dining session tied to reservation and table. For walk-in, create guest session without online booking after atomic availability check. A session owns all orders and final bill. Moving a session to a new table must validate availability for both and update audit, not create a parallel order.

## Staff order-taking

Server selects an active session from their assigned section, chooses menu items, quantities and permitted modifiers or notes (e.g. no onions), sees server-calculated prices and submits. Submitted ticket goes to kitchen. Menu price and tax rules are snapshotted on ordered items, so changing the menu later doesn't change an active or historical order. Out-of-stock menu items cannot be ordered until re-enabled. If a dish becomes unavailable after order, staff records cancellation/substitution rather than editing history.

Kitchen sees ticket reference, table number, item/quantity/notes, elapsed time and status. Avoid guest payment or unrelated contact data. Tickets can be split into separate batches for added orders; order states include DRAFT, SENT, ACKNOWLEDGED, PREPARING, READY, SERVED, CANCELLED. Maintain item-level states or explicit course batches so one delayed item doesn't block all tracking. Only authorized manager can void an already-prepared/served item with reason.

```mermaid
flowchart LR
 S[Waiter selects active session] --> O[Create and submit order]
 O --> T[Kitchen ticket]
 T --> P[Preparing]
 P --> R[Ready]
 R --> V[Served]
 V --> B[Cashier reviews bill]
 B --> C[Payment and receipt]
 C --> X[Close session and reset table]
```

Use event delivery or polling for immediate kitchen/floor updates; real-time messages are notifications of committed backend state, not the database itself. If the browser reconnects, refetch current authoritative state. Retried order submissions are idempotent; duplicate tickets do not lead to duplicate dishes.

## Waiter view and customer QR extension

MVP staff order entry is fully usable without customer QR. Later a QR code tied to a current session can show menu and let guests request/add items if allowed. Use a revocable session-specific token, no static table number as write authorization. A staff acceptance queue can prevent erroneous remote orders. Guest cannot access other tables, change prices, void items or send unverified payment status.

## Closing the table

After bill settlement and guest departure, close dining session. If unpaid/cash credit exception, manager authorizes reason and tracks debt; MVP normally blocks closing unpaid sessions. Mark table DIRTY, then AVAILABLE after reset. An upcoming confirmed party remains scheduled; clearing physical status does not delete future allocations.

# 10. Menu, billing, receipts and cash collection

## Menu manager

Owners/managers create categories, dishes, descriptions, image, price, tax category/configuration, active branch availability, popular tags and simple optional modifiers (e.g. add cheese). Archive rather than delete previously sold items. Menu changes affect new orders only. Customers see current availability and may see informative vegetarian/dietary labels supplied by the restaurant, not inferred guarantees.

Inventory, recipe costing, supplier purchasing and stock-based auto-availability are later modules. In MVP kitchen/manager explicitly mark dishes unavailable. This keeps scope aligned to dining workflow rather than rebuilding an ERP.

## Billing workflow

1. Cashier opens active dining session and sees sent/served item list with quantities, snapshot prices, approved discards/voids and prior payments.
2. System calculates subtotal, allowed discounts, tax/fees according to configured demo rule, rounding and grand total on the backend. No AI involved.
3. Apply eligible captured reservation deposit once. Reject a refunded or disputed deposit pending review.
4. Issue immutable bill snapshot/version, customer can review. If added items after draft, recalculate prior to final issue. After finalization, use an explicit adjustment/credit/reissued bill linked to original; do not silently mutate settled amount.
5. Record cash, verified online captures or split tender (e.g., cash + UPI test). For cash given, show change accurately; never count change as revenue. Partial payment remains outstanding.
6. Once settled, generate unique receipt/invoice number and printable page/PDF-capable browser print layout. Staff can reprint/share via permissioned link without changing totals.
7. Close session separately after guests depart. Record audit for discounts, void, refund, shift and reconciliation actions.

Support basic split tender in MVP, not complex item-by-item split bills or tipping rules. Later add individual guest split, tax compliance review, hardware printer integration and stock consumption based on confirmed recipes. Use exact integer paise for bill money; if calculating fraction percentages, choose explicit decimal rounding and document item vs invoice-level rounding. Demo totals use simple taxes of zero or declared test values, not a claim of statutory GST compliance.

## Cash and shift reconciliation

Cashier can record shift opening float and manual test receipts with authorized actor and timestamp. Closing report compares expected cash (opening float + cash payments - approved cash refunds/withdrawals) with counted cash; a difference requires explanation and manager review. Do not confuse gateway settlements, restaurant sales, or deposits with cash drawer funds. A manual entry is recording a verified external action, never initiating a real payment.

## Example scenario

Table 4 order: two starters ₹250 each, two mains ₹500 each, two beverages ₹150 each = ₹1,800, before any configured tax/discount. Captured ₹200 reservation deposit applied, ₹1,000 paid through test online checkout and ₹600 recorded as cash. Bill receipt shows total ₹1,800, payment methods and no outstanding. Kitchen ticket quantities and final bill remain traceable. If an entry is retried, it should not create extra items or allocate same payment twice.

# 11. Owner and manager dashboard

Owner is responsible for operations and configuration rather than taking every order. Design their dashboard as a decision screen with drill-down to supporting transactions, not a decorative chart.

## Key metrics

| Metric | Definition |
| --- | --- |
| Net food sales | Finalized dining bill food/beverage amounts after discounts/credits, excluding tax if labeled |
| Total billed | Final bill totals including configured tax/fees and credits |
| Collections | Verified captured/manual receipts less completed refunds by collection timestamp |
| Pending deposits/refunds | Deposits unallocated or in refund/exception review, not additional sales |
| Reservations | Confirmed, seated, completed, cancelled, no-show counts by clearly defined date basis |
| Table utilization | Occupied seat/table time divided by available seat/table time during service; choose denominator and label |
| Average check | Net sales ÷ completed checks (distinct bills) |
| Popular dishes | Units sold after recorded voids/returns; revenue and profit are distinct |
| Kitchen fulfillment | Median / p95 order sent-to-ready duration from timestamps |
| Cash variance | Counted closing cash less expected cash, reviewed by manager |

Do not claim profitability until ingredient costs, labor and expenses are tracked. A dish's revenue is not profit. Show units, sales date/timezone, filter by service or date and branch later. Use occupancy and no-show insights only when sufficient data exists. All calculations authoritative backend SQL/services, auditable against records.

## Owner modules

- Overview: today’s revenue, active tables, bookings, outstanding payments, refund exceptions.
- Reservations: upcoming, cancelled, no-show, walk-in and sources.
- Live service: floor map, active sessions and kitchen status.
- Menu: categories, dishes, availability, pricing snapshots.
- Sales & payments: bills, receipts, deposits, refunds, payment reconciliation and export.
- Staff & access: account invite, roles, deactivate, permissions.
- Settings: opening hours, table setup, slots, duration, deposit amount, refund policy, branding.
- Audit log: who changed a reservation, moved a table, voided a dish, granted a refund or changed access.

## Suggested staff permissions

| Action | Who can do it |
| --- | --- |
| Book/check-in/assign table | Host, manager |
| Create order and update served | Assigned waiter, manager |
| Acknowledge/prepare/mark ready | Kitchen, manager |
| Generate bill/record receipt | Cashier, manager |
| Menu price and availability | Manager/owner |
| Override policy or initiate eligible refund | Manager/owner; automatic policy within safe rules |
| Manage staff/permissions | Owner; tightly delegated manager |
| View financial reports/settings | Owner and authorized manager |

Backend enforces roles, resource scopes and state rules for every API request. A role is never just a hidden navigation button.

# 12. Functional requirements and priority

The following IDs can become development issue references. All M requirements are single-location MVP. V1 is post-MVP/pilot quality. L is deliberately later.

| ID | Requirement | Priority |
| --- | --- | --- |
| PUB-01 | Responsive branded site, location, hours and menu | M |
| RES-01 | Search available slots by date, party size and duration | M |
| RES-02 | Atomic hold/expiry; prevent overlapping active allocations | M |
| RES-03 | Guest booking contact, terms snapshot and confirmation | M |
| RES-04 | Phone and walk-in bookings, host view and check-in | M |
| RES-05 | Guest manage/cancel with secure access and cutoff | M |
| PAY-01 | Fake gateway, sandbox deposit and verified payment | M |
| PAY-02 | Idempotency, invalid signature/mismatch, late capture handling | M |
| PAY-03 | Automated eligible refund initiation and verified status | M |
| FLR-01 | Physical table states, session, reassignment and reset | M |
| MEN-01 | Menu categories, item prices, availability and snapshots | M |
| ORD-01 | Staff order entry, ticket submission and kitchen stages | M |
| BIL-01 | Bill amounts, deposit allocation and split tender | M |
| BIL-02 | Verified final online checkout, cash record and receipt | M |
| BIL-03 | Manager approval and audit of void, discounts, credit/refund | M |
| ACC-01 | Authentication, RBAC, branch/resource authorization | M |
| RPT-01 | Basic dashboard and reconciled sales/reservation reports | M |
| AUD-01 | Append-only audit history, reconciliation exception queue | M |
| OPS-01 | Reliable notification delivery, SMS/email integration, retry | V1 |
| OPS-02 | Backup/restore, monitoring, reconciliation and support runbook | V1, baseline in MVP |
| QR-01 | Session-scoped guest menu/orders with approval | V1 |
| BR-01 | Multiple locations of one chain, location selection/roles | L |
| SAAS-01 | Independent restaurant tenants, subscriptions, onboarding | L |
| AI-01 | Verified restaurant analytics assistant, read-only initially | L |

A requirement is complete only when the appropriate interface, API/business rules, persistence and failure paths work together and have evidence. A pretty placeholder or an API endpoint without the user journey isn't “done.”

# 13. Important edge cases and system rules

The real work is handling exceptions without making the data inconsistent.

| Situation | Expected handling |
| --- | --- |
| Last table booked concurrently | Only one allocation wins; alternate slot offered to other |
| Host phones in booking while another checks out | Same central availability rules; no bypass without reviewed explicit action |
| Hold expires during checkout | Release capacity; reconcile any later capture and refund if no valid reservation |
| Reservation resized or moved | Check replacement capacity transactionally, keep original if new slot fails |
| Restaurant closes unexpectedly | Manager cancels affected bookings with reason; eligible refunds tracked; notify guests when configured |
| Guest late / no-show | Arrival grace and documented host review; release future allocation safely |
| Dining session overruns next booking | Alert host, suggest reassignment; do not auto-seat two groups |
| Kitchen receives duplicated request | One durable ticket identified by idempotency key |
| Item price changes while ordering | Server validates snapshot/draft change; don't retroactively alter submitted price |
| Customer changes table mid-meal | Move same session after conflict check; no duplicate bill |
| Cashier double clicks pay | Stable internal request key; unique provider/payment ID |
| Payment captured, notification missed | Reconciliation fetch/provider event updates status with same posting service |
| Payment refund requested twice | One refund intent per approved action; cumulative bounds enforced |
| Partial payment remains | Show remaining balance; no false “paid” receipt |
| Wrong staff role tries refund | Backend rejects, audit security-relevant failure |
| Customer guesses other booking ID | Restricted lookup denied; no other guest information |
| Owner changes deposit policy | Existing reservation uses snapshotted terms; new ones use new policy |
| Network loss during busy service | Show failure/retry and refetch committed state; paper fallback for pilot; offline sync deferred |

Record state transitions with actor, source, time and reason. Never remove a posted financial transaction or bill because a user wants to correct history; add compensating record. Never accept price, deposit, eligibility or authorization exclusively from client-side UI. Server time and branch timezone determine cancellation cutoff. Protect all private information and use synthetic data in demo.

## Non-functional targets (proposed test goals; not promises)

- Zero overlaps after concurrent allocation tests, including expiration and reassignment.
- Zero duplicate business side effects when request/webhook delivery is retried.
- Zero unauthorized reads/writes in permission and branch isolation tests.
- Fast slot search/POS operations: aim p95 under 500 ms in a documented small staging workload, payment-provider time separately.
- Kitchen/floor display refresh within a few seconds after committed change (test network conditions).
- Visible pending/failed state and exception recovery; no false confirmation.
- Responsive mobile booking and desktop/tablet staff pages with keyboard-friendly controls, accessible labels and contrast.
- Backup restoration exercise and financial/booking invariant checks before live pilot.

# 14. Architecture direction before technical implementation

This chapter is intentionally high level. The separate repository documentation provides the implementation details, coding instructions and test contracts.

## Proposed stack

Next.js/React/TypeScript for guest and staff web UI, Python FastAPI backend, PostgreSQL database, SQLAlchemy + Alembic, Docker Compose local development, fake payment adapter followed by Razorpay test mode, Pytest integration tests + Playwright browser acceptance tests. One modular monolith initially, with clear domains. A background process runs hold expiration, event processing and reconciliation. Use polling first; add server-sent events or WebSockets for live updates when needed.

```mermaid
flowchart TD
 G[Guest website] --> API[Backend REST API]
 H[Host and floor view] --> API
 W[Waiter and kitchen UI] --> API
 M[Cashier and owner dashboard] --> API
 API --> AUTH[Authorization and branch context]
 AUTH --> DOM[Reservations, sessions, orders, billing, payments, reporting]
 DOM --> DB[(PostgreSQL)]
 DOM --> P[Test payment provider]
 P --> WH[Signed webhook ingress]
 WH --> DB
 DB --> JOB[Durable jobs and reconciliation]
 JOB --> DOM
```

Store actual booking allocations, holds, reservations, payment intents/captures/refunds, guests, branch and table configuration, sessions, menu items/snapshots, order lines/tickets, bills and allocations, staff identities/roles, and audit events. Critical operations use transactions and database constraints. The UI does not act as source of truth. Avoid introducing message brokers, microservices, vector databases or large compute for Phase 1.

Design organization and branch domain now: a restaurant brand can own multiple branches; one seeded branch active in MVP. Staff memberships are scoped to organization and permitted branch. Customer discovery does not list competing restaurants. Multiple independent tenants and software-subscription billing remain future scope. If implemented later, money should settle to each correctly onboarded merchant rather than a single developer account. A separate SaaS subscription payment buys software access, not a diner meal or deposit.

## Two payment paths, separate responsibilities

Deposit checkout confirms a reservation only after verified capture and valid hold. Dining checkout settles a bill using verified captures and one-time deposit allocation. Financial receipt states remain separate from table allocation states. Refund requests, provider status and guest-facing refund labels remain independent of whether a reservation was cancelled.

For production, check merchant onboarding, tax/receipt requirements, customer privacy, secure credentials, cancellation disclosures, support, chargebacks, backups and provider rules with relevant business/professional advisors. Test mode and a fictional demo avoid using live customer data or real funds.

# 15. Phased development plan

Earlier portfolio planning assumed 10–15 hours/week. This is a suggested 12–16 week learning schedule, not a fixed deadline; actual time depends on scope and familiarity. Each phase has a demo and test gate.

| Phase | Deliverable | Exit evidence |
| --- | --- | --- |
| 0: Product | Agree fictional client, scope, booking policy, wireframes | Review requirements, owner/guest journeys, open decisions |
| 1: Foundation | Repo, web/API skeleton, DB migrations, mock branding, CI | Clean clone works; health check, login and role test |
| 2: Menu & configuration | Public site + branch/table/menu admin | Guest sees current menu; staff config persists |
| 3: Reservations | Availability, allocation, hold/expiry, host bookings | Last-table concurrency, overlap and cancelled capacity tests |
| 4: Deposit | Fake gateway then sandbox checkout, cancellation/refund | Verified payment/late-capture/duplicate/refund matrix works |
| 5: Floor & dining | Check-in, walk-in, table session, assignment | Guest seated without duplicate session; floor status updates |
| 6: Orders & kitchen | Waiter order editor, kitchen tickets and states | Retried ticket no duplication; reconnect correct |
| 7: Billing | Final bill, deposit allocation, split tender and receipt | ₹1,800/₹200 example reconciles and receipt is stable |
| 8: Reporting | Owner dashboard, audit, reconciliation/export | Known seed totals; no deposit double counting |
| 9: Hardening | Browser tests, security review, deployment, backup restore, demo | Acceptance checklist passes; limitations recorded |

Possible weekly split: one week requirements/scaffolding, one auth/roles + settings, two menu/booking, two payments/refunds, one floor, two ordering/kitchen, two billing, one reporting, two hardening/demo, buffer as needed. If time slips, keep the complete booking-payment-to-dining-bill flow reliable; defer secondary screens and advanced UI polish. Do not remove correctness and tests to meet a date.

Manual local development and deployment first; automated lint/test CI from foundation. Automate deployment only after repeatable safe migrations. Keep a free local stack; cloud hosting may cost money or sleep/limit availability, so use a separate staging environment if needed and check provider limits. Demo with test data.

## No AI during Phases 0–9

The restaurant system is useful and complete without AI. Only after MVP is stable choose a later feature. Multi-branch support also follows the single-location gate. No requirement for real customers until a pilot is validated and real payment/compliance/operations reviewed.

# 16. Expansion and optional AI

## Same owner, multiple locations

Each branch has its own menu availability/prices as needed, opening hours, floor/table model, policies, staff memberships, reservations, kitchen tickets, financial records and local reports. Guest opens the restaurant brand website, selects location, then availability is calculated only for that branch. Owner views consolidated and branch-specific performance. Branch managers cannot see other branches without permission. Branch-specific timezones and merchant settlement mapping become explicit if relevant.

One brand / many branches is not the same as many independent businesses. Later, SaaS tenant onboarding adds data isolation between owners, tenant settings, plan entitlements and subscription management. Do not attempt full multi-tenant launch with no pilot. Maintain distinct payment flows: guest pays restaurant; owner pays software company. Future real multi-merchant settlement requires approved provider arrangement.

## AI as a single optional feature

Recommended first AI capability: **Owner analytics assistant** that answers questions about the restaurant from verified business data. Owner asks “How much revenue did we make in November?”, “Which tables were most utilized?”, “Which menu items sold best?” or “Why were Saturday wait times high?”

Backend exposes vetted read-only metrics/functions over authorized branch/date filters. LLM interprets question, selects a permitted metric/tool, explains verified result and states period and source. It does not calculate authoritative revenue from raw chat, write arbitrary SQL with unrestricted access, approve refunds or create bookings. It must decline questions not answerable with data; profit questions require cost records. It should not expose personal guest information, other branches or unverified business claims.

Possible later predictive feature: use historical reservations to estimate no-show demand or service load, compared with a non-AI baseline and displayed as recommendations. Do not use unvalidated scores to automatically penalize guests. AI should have measurable value, e.g. time to answer a management question and exact agreement with official reports.

Product remains functional if model is unavailable, expensive or removed. The AI extension is independent of core release and should be evaluated before adoption.

# 17. Software design decisions and portfolio experiments

## Why this is worth discussing in interviews

Instead of “I made a restaurant website,” describe how you made three disconnected processes work as one trustworthy system:

- Reservation capacity under concurrency: prove two guests cannot book the final overlapping physical table.
- Payment systems under uncertainty: prove a late/doubly delivered verified capture does not confirm an expired hold or create a second receipt/refund.
- Real-time operations: prove kitchen ticket events survive disconnect/reconnect and order retries do not create extra dishes.
- Financial correctness: prove a deposit is collected once, allocated once, and does not inflate sales; cash and online receipts reconcile.
- Role security: show guest cannot see another booking; kitchen cannot see financial reports; cashier cannot grant themselves management roles.
- Design evolution: prove one branch works before adding locations while preserving scoped data model.

## Optional table allocation experiment

After MVP, generate realistic synthetic party sizes, arrival times and dining durations, compare first-fit and best-fit table assignment on exactly the same arrivals. Measure accepted guest count, table/seat utilization, rejected parties even when seating could be allocated differently, and assignment latency. Model reset buffers and constraints; use deterministic algorithms initially. Don't claim an improvement unless results show it; preserve seeds and reproducibility. This experiment can provide an engineering story without turning the product into an AI application.

## Portfolio deliverables

- Git repository with documented clean-clone setup, architecture/ER diagram, decisions, migrations, test data and automated checks.
- Deployed staging demo or local video with synthetic data; mock owner/host/kitchen/cashier accounts and test-only provider.
- Demonstrate guest booking > deposit > check-in > kitchen > bill > deposit adjustment > receipt, and cancellation/refund as a separate case.
- Show actual concurrency test output, signed-event replay test, recovery and reconciliation results.
- Explain trade-offs and postponed features in README and short demo narrative; claim only implemented and tested behaviors, no fictional client success.

# 18. Acceptance criteria: end-to-end product review

A working demo must satisfy the following gates. These are specifications to test, not tests already run.

## Guest and reservation

- [ ] Mobile website can show menu, opening hours and location without login.
- [ ] Guest can query slots, reserve with test payment, see clear terms and manage link.
- [ ] Two overlapping bookings for same table cannot both succeed; hold cleanup releases only expired holds.
- [ ] Staff phone booking and walk-in share capacity with online bookings.
- [ ] Early cancellation creates one verified refund workflow; late cancellation follows snapshotted policy.
- [ ] Late capture or missing callback has explicit recovery without overselling/refund duplication.
- [ ] Expired or invalid manage token cannot expose reservation or bill.

## Restaurant operations

- [ ] Host can check in, seat and open one dining session; move only to available table.
- [ ] Waiter can order available items, see kitchen status and serve.
- [ ] Kitchen sees relevant tickets only; retries do not duplicate orders; reconnect restores state.
- [ ] Price snapshot stable after menu changes; voids and credits auditable.
- [ ] Cashier produces exact bill and receipt with eligible deposit and partial/split payments.
- [ ] Completed paid session closes and table resets; future bookings preserved.

## Business, security and quality

- [ ] Authorized owner sees accurate reports and underlying records, deposits not double-counted.
- [ ] Staff roles and branch scopes reject unauthorized resource operations.
- [ ] Payment, refund and booking invariants reconcile across success/failure/duplicate/out-of-order events.
- [ ] API and frontend work from clean clone, and schema migrations reproduce test state.
- [ ] Staging/demo uses fake data, test keys only, no live guest payments, no secrets committed.
- [ ] Backup can be restored; logs identify exceptions without storing sensitive payment/guest data.
- [ ] Document workload, test results and measured limitations; provide a short demo.

Before calling something pilot-ready, add actual restaurant acceptance, signed-off policy/merchant/legal settings, support and recovery plan. Existing providers have years of mature functionality: do not promise feature parity.

# 19. Open product decisions to review before coding

These defaults allow a portfolio build to start, but they remain configurable proposals until the project owner approves them.

| Decision | Proposed default |
| --- | --- |
| Restaurant type | Single casual-dining location under a fictional brand |
| Restaurant name/visual identity | Choose fictional brand; TableFlow is working system name |
| Guest reservation | Website guest checkout; secure manage link, no mandatory app/account |
| Operating hours & seating | Lunch/dinner, sample table set, one-table assignment |
| Deposit | ₹200 per booking; fake/sandbox only |
| Cancellation | Full refund at least 24h before start; 48h configurable |
| Deposit application | Apply verified non-refunded deposit once to final bill; overage refunded |
| Rescheduling | Cancel/rebook or authorized host-assisted replacement after atomic recheck |
| Table hold | 10-minute expiry; safe late-capture refund exception |
| No-show | 15-minute grace, staff review, late policy snapshot |
| Ordering | Waiter-to-kitchen first; customer QR ordering later |
| Payment provider | Fake adapter then Razorpay test mode |
| Customer communications | On-screen confirmation and restricted link first; sandbox notifications later |
| Tax/receipt | Demo calculation and simulated receipt, qualified review before live |
| Development style | Feature slices with Codex/Claude, review diff and tests per task |
| Branch/SaaS/AI | Future milestones after MVP, no initial implementation |

Things to confirm in a real client discovery: opening hours per day, holiday overrides, seating duration by party size, accessibility and group accommodation, walk-in practices, cancellation and no-show policies, taxes/discounts, current POS and hardware, staff permission needs, internet reliability, receipt delivery, backup/support expectations, data retention and merchant/payment setup.

This document is a reviewed planning proposal rather than signed client requirements. Keep a change log if owner changes a policy or scope later; do not ask the coding agent to invent business rules when unresolved.

# 20. Review verdict and what to do next

**Verdict: build the single-location product.** It is a credible first full-stack software engineering portfolio when you finish one complete real-world workflow and test the difficult failure cases. It is not a new category of software or a validated commercial opportunity; market validation can wait until the core works well.

## Consistency review

The specification has been cross-checked against the agreed product constraints:

- One hypothetical restaurant/branch first; same-owner chain next; independent tenants and subscriptions later.
- Guests need no downloaded app; customer website and staff system share one backend.
- Payments are present early in the reservation journey, with explicit deposit/refund/cutoff, verified capture, expiry, late capture and bill adjustment rules.
- Staff workflow connects reservation, physical seating, dining session, kitchen, bill and receipt; each has separate state and authority.
- AI is not required for any MVP workflow; verified deterministic analytics remain source of truth when AI is introduced.
- Release boundaries distinguish a portfolio MVP, live pilot requirements, multi-branch expansion and SaaS.
- Open business assumptions are clearly marked rather than presented as client facts.
- Acceptance criteria cover concurrency, idempotency, authorization, refunds, totals and recovery.

## Immediate next actions

1. Read this document end to end. Decide whether the fictional restaurant journey and scope are right.
2. Review the proposed policies in section 19 and change them if needed before implementation.
3. Read the separate beginner guide and place the repository-ready starter documentation into your new project directory.
4. Ask Codex to plan the foundation milestone only. Approve the plan, generate the skeleton, run it and inspect results before asking for the next module.

**Do not begin with AI, SaaS subscriptions, multiple branches, or the whole kitchen-and-billing system in one agent prompt.** Start with a simple branded site, authenticated staff view, database and one reliable reservation flow. Build upward in vertical slices.

## References for implementation and comparison

- [Petpooja restaurant billing](https://www.petpooja.com/poss/restaurant-billing-software), [OpenTable reservations](https://www.opentable.com/restaurant-solutions/products/reservation-management/), [Toast POS](https://pos.toasttab.com/restaurant-pos/)
- [Razorpay Standard Checkout](https://razorpay.com/docs/payments/payment-gateway/web-integration/standard/integration-steps), [webhooks](https://razorpay.com/docs/webhooks), [payment APIs](https://razorpay.com/docs/api/payments)
- [PostgreSQL row locks](https://www.postgresql.org/docs/current/explicit-locking.html)
- [FastAPI](https://fastapi.tiangolo.com/tutorial/) and [Next.js](https://nextjs.org/docs)

Verify provider and framework details at implementation time. No software has been built or tested yet; this review assesses the plan itself.

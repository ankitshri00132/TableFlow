# TableFlow — test strategy and acceptance specification

The matrix below describes full-product acceptance requirements; it is not a claim that all workflows are implemented or tested. M1 evidence is in STATUS.md; M2 evidence is maintained separately in its implementation record. The owner is learning, so test behavior through real API and browser entry points, not just mocked helper methods. Pure unit tests cover policy/date/math when those workflows are approved; real PostgreSQL integration tests cover locks, state, constraints and retries; Playwright covers end-to-end UI. Fake gateway controls future payment events deterministically; manual sandbox smoke validates provider integration, labeled test only. Use independent DB connections with synchronization barriers for race tests. Seed fictional one organization/branch plus additional branch/organization in security fixtures only; no multi-branch customer UI needed in MVP.

## M2 approved acceptance boundary

Public profile/menu/location and hours; permitted Owner/Manager setup/menu persistence; Kitchen denial; branch/org/nested-reference isolation; exact integer-paise prices and local-only image allowlist/fallback; unavailable/archived visibility; parent archive/restore rules; atomic audit/replay, stale-edit and independent-connection concurrency tests; empty/populated-M1 upgrade and disposable rollback/reapplication; preserved M1 regressions; production build and desktop/tablet/mobile browser checks. Original proposal policy-version tests are explicitly removed from M2 scope: **no booking-policy tables/references/endpoints/UI/seed or policy acceptance tests**. Future order snapshot I6/O02 checks remain M6. Record exact commands/results and limitations in [m2-restaurant-configuration-implemented.md](decisions/m2-restaurant-configuration-implemented.md).

## M3 approved acceptance boundary

Use the [M3 implementation record](decisions/m3-table-reservations-implemented.md) for actual results. M3 covers R01–R05, expiry and replacement from R06, R09, staff cancellation and manual no-show, configuration conflicts, and scoped access/retention with isolated local data. Later milestones cover paid capture and refunds, guest cancellation after confirmation, moves, walk-ins and physical table operations.

## Invariants

I1: For each physical table and branch, active allocation intervals must never overlap; expiry/cancel releases only correct allocation.
I2: One open dining session per table/reservation; table move retains session and order/bill history.
I3: Confirmation requires live active allocation and verified sufficient required deposit or explicitly permissioned no-deposit booking.
I4: Each idempotent action has at most one durable side effect; same provider event or capture is not posted twice.
I5: Total verified money/allocations/refunds are consistent. Refund+reserved refund+active allocation cannot exceed payment captured amount. Deposit counted as collected once and applied once; never double count sales.
I6: Every bill/order snapshot remains stable after menu changes; correction is linked and auditable.
I7: No unauthorized resource read/write by guest or wrong role/branch; public DTO excludes internal data.
I8: No live keys or real PII in demo; secrets/card information not persisted or logged.

## Test matrix

| ID | Given / action | Expected |
| --- | --- | --- |
| R01 | Slot requested outside hours or beyond horizon | Invalid, no allocation |
| R02 | Party larger than any eligible table | No booking, alternatives/contact |
| R03 | Two simultaneous requests for final physical table overlapping | One hold, one conflict |
| R04 | Adjacent intervals: 20:00–21:45 vs 21:45–23:00 | Allowed only if service hours permit |
| R05 | Retry same hold key; then key+different inputs | Same hold; mismatch rejected |
| R06 | Expire hold, new guest books, delayed capture original | New allocation preserved; original deposit refund/exception |
| R07 | Two requests move reservation into same table | At most one succeeds; failed reservation intact |
| R08 | Cancel before/at/after inclusive cutoff | Full/full/no automatic refund |
| R09 | Updated policy after booking | Old snapshot still applies |
| R10 | Walk-in and online booking race | One wins overlapping allocation |
| P01 | Checkout success screen without valid capture | No false confirm |
| P02 | Valid provider capture while guest tab closed | Durable confirmation once if hold active |
| P03 | Wrong signature/order/account/amount/currency | Reject or reconcile captured mismatch, no false confirmation |
| P04 | Same event repeated; other event same payment ID | One payment and state effect |
| P05 | Authorized event arrives after captured | Capture remains confirmed |
| P06 | Cancel twice / refund request uncertain / repeated processed events | One refund intent, no over-refund, correct final status |
| P07 | Refund pending then fails | Visible pending/failure, capacity released, no claim refunded |
| P08 | Restaurant cancels an eligible booking | Full unapplied deposit refund regardless of guest cutoff |
| F01 | Host check-in/seat twice | One session, correct table |
| F02 | Walk-in overruns future booking | Alert, no double seating |
| F03 | Move seated party | Same orders/session; validate new capacity |
| O01 | Send order twice with same key | One kitchen ticket |
| O02 | Reprice menu after item ordered | Historical price stable |
| O03 | Order unavailable item; unauthorized void | Denied; reason/audit |
| O04 | Disconnect/reconnect kitchen UI | Refetch correct state |
| B01 | ₹1,800 issued, ₹200 deposit, ₹1,000 online, ₹600 cash | Paid ₹1,800, due zero; sales once |
| B02 | Retry deposit allocation and final payment | No double money |
| B03 | Refund pending or refunded deposit attempted | Excluded until resolved |
| B04 | ₹200 deposit vs ₹150 bill | Apply ₹150 at most, remaining ₹50 liability/refund |
| B05 | Add item after issued bill | Explicit credit/reissue/version workflow, no silent change |
| B06 | Close unpaid session | Denied unless explicit approved audited exception |
| B07 | Reprint receipt | Same receipt number/snapshot |
| S01 | Guest guesses reservation/bill ID, expired token | Denied, no other customer data |
| S02 | Kitchen reads payment report, cashier grants owner | Denied backend |
| S03 | Unauthorized branch/organization ID in URL/body | Denied/404, no association |
| S04 | Missing CSRF / tampered input / secrets in logs | Rejected, masked logs |
| A01 | Seed deposit and bill across dates | Sales/collections period rules correct |
| A02 | Known occupancy intervals | Labeled correct table utilization |
| X01 | Migrate empty DB and restore demo backup | Records persist; all invariants reconcile |
| X02 | Browser desktop/mobile end-to-end | Menu, hold, deposit, check-in, kitchen, bill, receipt/cancel workflows |

## Run and evidence

M1 documents actual commands to install locked dependencies, start db, migrate, seed, run API/UI, run backend lint/format + unit + integration tests, frontend lint/typecheck/build, E2E. CI should reproduce supported setup with separate test DB. Before review, state exact commands/exit codes, what was mocked vs sandbox verified, and any skipped checks. Save small synthetic screenshots/videos and benchmark methodology. No performance or security guarantee from a single passing test.

## Optional repeatable manual review

Read docs/optional-skill/reservation-review/SKILL.md by explicit request after reservation/payment changes. It is a template, not installed behavior. Do not add new code or perform real financial actions during review.

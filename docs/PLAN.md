# TableFlow — milestone plan

Do not execute multiple milestones in one prompt. Complete the current milestone and gather test/demo evidence before proceeding with owner approval. M0 is review-only; STATUS.md starts unimplemented. All monetary operations fake/sandbox only.

| Milestone | Work and acceptance gate |
| --- | --- |
| M0 Product review | Review PRODUCT.md §19, resolve default policies, choose fictional branding, approve scope |
| M1 Foundation | Git repo skeleton Next.js + FastAPI + PostgreSQL Compose, migrations, test fixture, CI, two public/authorized routes, login/role prototype. Clean-clone setup and checks run. No other feature |
| M2 Branch/menu | Owner-approved amendment: reuse one org/branch; profile, areas/tables, weekly/dated hours and public site/menu; protected Owner/Manager configuration, audit/replay/version checks, approved 28-dish local-photo seed. Entire booking-policy configuration deferred to M3. Scope tests; order price snapshots remain M6. See M2 implementation record for verified progress |
| M3 Reservation | Service-hour check, smallest-fit atomic hold/expiry and host booking views (fake no-payment policy for local flow only); direct conflict/retry/expiry tests. Public paid reservation cannot confirm without payment once M4 enabled |
| M4 Deposit and refund | Fake adapter + sandbox provider with signed/webhook handling, manage/cancel and 24h policy. Late/duplicate/invalid capture/refund tests, receipt and guest confirmation |
| M5 Floor/dining | Check-in/seat, walk-in, allocation transfer, table status/session close. Session duplication/move/overrun tests |
| M6 Kitchen orders | Menu item snapshots, waiter ordering, idempotent ticket, kitchen states and polling/reconnect. Race/void/availability checks |
| M7 Bill and final payment | Server calculation, one issued bill, deposit allocation and split tender, checkout/manual record, printable receipt. ₹1,800 scenario and replay/refund tests |
| M8 Reports/audit | Deterministic sales, collections, occupancy, reservations, exception queue, staff access. Known seed totals and scoped exports if needed |
| M9 Hardening/demo | Full E2E, integration concurrency/financial tests, accessibility, CI, staging/manual deployment if authorized, backup/restore, demo and measured report |
| M10 Future only | Same-owner multi-branch, tenant SaaS or read-only AI assistant, each explicitly separately approved |

At 10–15 hr/week, roughly 12–16 weeks for M1–M9 learning-first; estimate not deadline. M1 and M3/M4 should be small, reviewable slices. Build minimal complete flow; defer additional modules and widgets if behind.

M2 authorization is recorded in [m2-restaurant-configuration-implemented.md](decisions/m2-restaurant-configuration-implemented.md). The original M2 proposal is immutable historical planning. M3 must first obtain explicit approval of booking-policy values/configuration and operational rules; M2 does not approve deposit, cancellation cutoff, duration, buffer, hold or grace values. Each milestone needs an approved immutable proposal, a separate feature branch and a separate `-implemented.md` evidence record before owner review/merge.

## Issue template

- ID/title; role and story; relevant requirement IDs from PRODUCT.md.
- Current behavior and desired change; explicit non-goals.
- Files/modules, schema and API changes; confirm role and branch scope.
- Acceptance cases: success, invalid input, permission, retry, concurrency/payment edge where applicable.
- Commands to run; actual outputs, known limitations and rollback/recovery.
- Update STATUS.md and docs if contracts change, then present diff for review.

## First prompt (plan only)

Read AGENTS.md, docs/PRODUCT.md (especially sections 4–13,19), docs/ARCHITECTURE.md, docs/DESIGN.md, docs/PLAN.md and STATUS.md. I am using a coding assistant for the first time. Before changing files, explain the project and propose **M1 only** in plain language. Include repository structure, stack/version selection, auth strategy, initial migration, Docker/Postgres setup, test/CI plan, exact commands to use after scaffolding, data/security constraints, and acceptance checklist. State assumptions or decisions I must approve. Do not create application code, install anything, deploy, connect accounts or charge money yet.

## After owner approves M1

Implement only the approved M1 plan. Create the skeleton, environment placeholders, health/readiness endpoints, migration and initial test(s), frontend page that calls API, basic scoped auth/role prototype and CI. Run setup from a clean state and report actual commands/results. Use only local fake data. Do not build reservations, payments, kitchen, SaaS or AI. Explain the important files and how I can run it myself. Stop for review.

## Later examples

M3: implement one-table allocation and expiration, run true concurrent PostgreSQL tests with two separate connections, show exact results; no payment live. M4: add fake payment plus sandbox integration, verify signed captured payments, race expiry vs confirmation, cancellation and duplicate/out-of-order events. M7: implement invoice and deposit allocation, test ₹1,800 minus ₹200 deposit with ₹1,000 online and ₹600 cash. Do not move to next milestone without approval.

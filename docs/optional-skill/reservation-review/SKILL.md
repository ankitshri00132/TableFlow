---
name: reservation-review
description: Review TableFlow reservation, allocation, deposit, cancellation or refund changes for data consistency, concurrency, security and test evidence. Use after implementing or reviewing these domains, not for unrelated UI or initial scaffolding.
---

# Reservation safety review (optional template)

This document can be read manually in a task. It has not been installed as a Codex or Claude skill. Only package/install if the project owner requests that workflow later.

1. Read AGENTS.md and docs/PRODUCT.md sections 6–8,13; docs/ARCHITECTURE.md sections 4–6; docs/ACCEPTANCE.md R/P/B tests and STATUS.md.
2. Inspect actual implementation and Git diff, without overwriting user work. Identify every writer of table allocation, payment, refund and booking state.
3. Check half-open overlap, locking/constraints and consistent lock order, expiration and reassignment atomicity, hold-vs-capture race, no release of unrelated allocation.
4. Check signed webhook/provider verification, processing durability, separate event and payment ID dedupe, refund bounds, policy snapshot cutoff, deposit one-time allocation, and role/branch isolation.
5. Inspect real tests. Run only local allowed tests that exist; verify concurrent tests use independent DB connections and check stored records, not just HTTP codes. Never use live keys or real payments.
6. Classify findings by severity, give exact files/functions, scenario and smallest recommendation. State commands/results and unknowns. Do not modify code unless separately asked; do not declare the feature safe if required checks were not run.

Output: summary; critical/blocking findings; remaining important risks; evidence and test gap list; proceed/hold recommendation.

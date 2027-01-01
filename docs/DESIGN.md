# TableFlow — user experience and interface design

## Design principle

Build a genuine restaurant brand site and an operationally efficient staff workspace, not one generic admin dashboard. A fictional warm, modern dine-in brand can be titled "Juniper Table" for seed data; this is a placeholder, not an actual client. Use text/placeholder imagery rather than copying existing brand photos. Customer site: inviting, mobile-first, high contrast. Staff: neutral visual style, dense but legible, fast keyboard/tablet interactions. Consistent typography, spacing, semantic status colors plus labels, and accessibility.

## Public routes

M2 approved screens extend the existing cream/forest identity: `/menu` with category/search, original fictional descriptions, integer-paise INR display, supplied labels/unavailability, three local licensed stock photographs and plate fallback; `/locations` with Noida text, visibly fictional contact placeholder, weekly/dated hours and Asia/Kolkata; home links/summaries read the same API. No working reserve/payment controls. Stock photos are explicitly illustrative, with accessible fallback and source/license credits.

`/staff/menu` supports Owner/Manager category/item editing, order/price/tags/availability, local photo selection and safe archive/restore. `/staff/settings` supports Owner-only profile/contact plus Owner/Manager area/table and weekly/dated-hours setup. No booking-policy or staff-membership controls. Conflicts preserve unsaved fields until the user chooses to refresh; retryable submission reuses its key/payload. `/staff` retains identity/logout/owner check and adds permitted shortcuts. Keyboard labels, pending/error/empty states and responsive layouts remain required. See the separate M2 implementation record for actual browser evidence, not the historical screen inventory below.

M1 owner-approved identity: Juniper Table, Asia/Kolkata, cream/forest UI. Only `/`, `/staff/login` and the minimal `/staff` prototype are implemented. The full screen inventory below remains future work. M1 uses original CSS artwork and system fonts, with no external imagery or font requests.

| M1 token | Value |
| --- | --- |
| Cream background | #f6f3e9 |
| Forest / primary action | #173e32 |
| Body text | #24342c |
| Secondary text | #536459 |
| Paper panels | #fffef8 |
| Borders | #d4d9cd |
| Error text | #8a2525 |
| Focus outline | #aa6316 |

M1 includes a skip link, visible keyboard focus, explicit form labels/autocomplete, status/error announcements, disabled pending actions and 48px form controls/buttons. Browser smoke checks 1440px, 820px and 390px layouts; this is not a full accessibility certification.

| Route | Layout and required behavior |
| --- | --- |
| / | Hero, restaurant intro, cuisine, hours, location, menu and Reserve CTA |
| /menu | Search/categories, price and availability, item details, dietary info supplied by restaurant |
| /locations | One location default, map/contact/opening info; future chooser |
| /reserve | Branch, date, party size, slots, details, policy review and CTA |
| /reservation/manage/[token] | Verified reservation status, cutoff, cancellation and refund tracking |
| /bill/[token] | Restricted bill details, deposit credit, balance, test checkout and receipt |

Mobile reserve form: single column, step progress, disabled slots shown with why when appropriate, clear timezone, bottom primary CTA. On checkout show hold countdown based on server expiry; do not rely on browser to release hold. If slot lost before payment show alternatives. Pending payment screen says verifying with refresh/status polling. Display unique confirmation reference only after verified booking. Confirmation can be saved/printed. No mandatory login. Error messages plain and actionable. For manage link, never expose raw long-lived token in trackers or logs.

## Staff routes

| Route | Interface |
| --- | --- |
| /staff/login | Secure login, failure feedback, no hardcoded public demo password |
| /staff | Today summary, role-specific shortcuts |
| /staff/reservations | Day timeline/list, date/status filters, add phone booking, check-in/cancel/move |
| /staff/floor | Table grid/plan, capacity, physical state, next booking, occupancy elapsed |
| /staff/sessions/[id] | Guest count, assigned table, orders, statuses, bill CTA |
| /staff/kitchen | Kanban columns Sent/Preparing/Ready, ticket cards with age and item notes |
| /staff/menu | Categories/items, price, availability, edit/archive |
| /staff/bills/[id] | Bill snapshot, deposit, payment breakdown, amount due, receipt |
| /staff/payments | Captures, refunds, exceptions, reconcile detail |
| /staff/reports | Sales/collections/reservations/occupancy; date-range, totals, chart/table |
| /staff/settings | Branch, tables, hours, booking policy and staff memberships |
| /staff/audit | Filter by event/actor/reference, read-only history |

Layout: fixed desktop side navigation; compact top bar with active location, time/service, role and log out. Tablet layout collapses nav. Host floor cards show text+color, not color alone; a future booking and a dirty table are different concepts. Host's action menu validates state/permissions. Kitchen view uses large tap targets and ticket age; no guest contact or financial data. Cashier bill emphasizes grand total, deposit applied, net paid and balance. Reports label business timezone and time domain.

## Minimum component inventory

Button, text field/date/time controls, party stepper, loading/skeleton, slot card, status badge, money amount, table card, ticket/card, dialog, toast/banner, paginated list/data table, filter, printable bill, empty/error state, confirmation screen. Use accessible HTML controls; aria labels only where needed, tab order and keyboard usage. Display amounts in INR with paise rounding, consistent date formatting, and explicit status terms.

## Page behavior standards

- Server state refetch after mutation and reconnect; stale local optimistic update must not present a payment or booking as confirmed before server verifies.
- All API errors show safe message; if conflict, offer available alternatives or refresh. Never leak internal IDs or stack traces.
- Disable duplicate submit as UX only; server idempotency remains mandatory.
- Empty state: actionable “No reservations for this date,” not a broken chart. Pending state: spinner/status and ability to retry safely. Error: recovery option and correlation reference if useful.
- Role-specific navigation is convenience, not security.
- In M1 choose a coherent UI token/color scheme and document it. In every UI task verify the actual browser entry point at mobile and desktop/tablet dimensions. Add screenshots only if based on fake data.

## MVP demo script

Public site > menu > reservation slot > test deposit checkout > confirmation > host dashboard > check-in/seat > server sends order > kitchen acknowledges/ready > cashier bill applies deposit > verified test payment or cash record > receipt > reset table > owner dashboard. Separately show early cancellation/refund and concurrent last-table example. No AI screen in MVP.

# ebos workspace

The app-owned workspace is served at `/ebos`. It uses standard ERPNext transactions and permission checks;
it does not replace advanced ERPNext functionality or override framework CSS/JS.

## Installation and validation

Deploy this ERPNext source together with a compatible Frappe source through a dedicated ESAFE Cloud Release Group.
The `ebos/version-16` branch is based on ERPNext 16.64.2 and declares Frappe >=16.0.0,<17.0.0.
Installation and runtime compatibility with earlier 16.x releases still need verification.
Use the compatible Frappe `version-16` source in ESAFE Cloud. This current v16 baseline requires Python 3.14+.
Run the normal site migration to install
`Ebos Settings`, then clear the site cache and open `/ebos` as a System User. No separate frontend install or
build step is needed for the workspace assets. The normal bench assets/deployment process still applies.

System Managers configure business profiles and country. Home mode and theme are saved per user. Company
selection filters company-linked records; assigned ToDo items are personal and may span companies.
People features require the relevant installed DocTypes and permissions; full payroll requires compatible HRMS.

The current implementation provides the workspace, guided sales/purchasing, Easy Accounting tables, and monthly expense drafts. Advanced transactions
and draft review/submission remain in their full ERPNext forms. New general process automation, payroll/incentives, and external
WhatsApp/AI/calendar/payment providers are later milestones, not completed integrations.

## Guided sales journey

Open **Business flow → Sales journeys**, the Sales order stage, or an order in the sales work queue.
Search by order/customer and page through permitted orders in the selected company, including completed and cancelled orders.

- Delivery and billing progress uses the Sales Order's maintained percentages. Settlement shows the number of
  visible submitted non-return invoices with no positive outstanding balance; it is not an order cash-receipt percentage.
- Linked deliveries, invoices, returns/credits, and invoice-referenced Payment Entries retain their normal read permissions.
  A document spanning multiple orders is shown as a whole. Invoice totals use invoice currency; outstanding balances use party-account currency.
- Prepare a Delivery Note from the order, an invoice from a submitted delivery, or a direct invoice when the order
  is configured to skip delivery notes. Standard v16 mappers determine remaining quantities and validate documents.
- Payment preparation accepts a partial/full amount in party-account currency and a real reference/date. It uses the
  company's configured bank/cash account through ERPNext. Review accounts, exchange rates, receipt attachments,
  payment terms/discounts, and allocations before submission.
- Every action saves a draft and returns a review link. Submitting remains an explicit action in the full ERPNext form,
  including existing approvals and stock/accounting checks. Refresh ebos after changes.
- Existing drafts block another draft in that stage. A hidden draft produces a generic review message without its name.
  ebos serializes preparation with source-row locks and checks draft existence again before insertion. This is not
  a global idempotency guarantee for documents independently created in Desk or other integrations.
- Cancelled/draft orders have no preparation actions. Closed/on-hold orders can still collect existing submitted invoices.
  Returns, credit creation, advances, Journal Entry receipts, and reconciliation remain available in advanced ERPNext;
  this first journey lists invoice-referenced Payment Entries, not every settlement source.

No new DocTypes or schema changes are required for this journey. Deploy normal app assets/source and clear site caches.
The real-site integration test below is required before release; this checkout has no running bench/site.

## Guided purchase journey

Open **Business flow → Purchase journeys**, the Purchase stage, or an order in the purchasing work queue.
Search by order/supplier with company scope and pagination. Receiving and billing progress use Purchase Order
percentages; settlement counts visible submitted non-return bills without a positive outstanding balance.

Goods orders prepare a Purchase Receipt draft, then a Purchase Invoice draft from a submitted receipt.
Service-only orders can bill directly from the order. Fixed assets still require receiving in this guided flow.
Subcontracting and supplier-direct deliveries use advanced purchasing forms rather than this receipt shortcut.
Bills require the supplier's actual bill number/date. Returns/credits remain visible and use advanced forms for creation.

Supplier payment drafts use the standard v16 payment mapper with Purchase Invoice references and the company's
configured bank/cash account. Amounts use party-account currency; partial payments are supported. Real payment
reference/date are required. An on-hold bill is blocked until released, including a recheck under the source lock.
Drafts do not settle balances and this feature does not transmit money to a bank or payment provider.

Existing drafts block repeat preparation. Names of hidden drafts are never returned. Read/create permissions,
document validation, and existing approvals apply. Review quantities, rejected goods, taxes, warehouses, payment
terms, exchange rates, and allocations in the full form before submitting. A source receipt/bill may span orders.
Refresh the journey after submitting or changing documents.

## Easy Accounting tables

Open **Easy Accounting** in the ebos sidebar or app workspace. Six spreadsheet-style views cover supplier bills,
customer invoices, payments/receipts, bank management, monthly expenses, and cash flow. Tables provide sorting
for document views, search, date filtering where applicable, pagination, sticky headers/actions, per-currency
totals, and CSV export of the shown rows. Bank and cash-flow views use their fixed ledger order. Export protects
text cells against spreadsheet formula execution. Draft payment notes use a modified-time check before saving.

Manual payments are prepared against submitted customer invoices or supplier bills, with a chosen company
bank/cash ledger, partial/full amount, and actual reference/date. Review exchange rates, allocations, and bank
details before submitting in the full form. These actions never initiate a bank transfer. Existing Payment Entries,
including unallocated payments/transfers created through advanced forms or other apps, remain visible in the table.

Private PDF/PNG/JPEG transfer receipts up to 5 MB can be attached to invoices and payments. Parent-document write
permission and File create permission are required. Private attachment links retain normal site authorization.
An attachment does not verify settlement, post a payment, or reconcile a bank statement.

Bank management links company bank accounts to existing bank ledgers, masks account numbers, shows permitted
ledger balances as of today, and supports adding banks/accounts and setting a default. The ledger defines currency;
the company supplies country context. Additional cash/bank ledgers and detailed account edits use standard forms.
No bank directory, bank feed, or provider connection is simulated.

Cash flow uses permission-filtered, uncancelled GL entries for asset bank/cash accounts. It includes inactive ledgers
for historical accuracy, uses the default finance book plus unassigned entries, and keeps account currencies separate.
Opening adjustments are separate from ordinary inflow/outflow. Internal transfers appear as movements on both accounts;
they net to zero across included same-currency accounts. Credit-card liability ledgers are excluded from cash positions.
Currency summaries cover the full selected range (up to 366 days), while table pages contain up to 40 rows. This is
ledger movement/position reporting, not a forecast, bank-statement balance, or statutory cash-flow statement.

Monthly expenses use a clean, non-stock Purchase Invoice draft as the template. Create one with the expense form,
review taxes/cost centres/currency rate, then set a monthly schedule. Keep the template as a draft and enter real supplier
bill references on generated bills. Stock, fixed assets, purchase-order/receipt links, supplier bill numbers, existing
schedules, and return documents are rejected as new templates by the schedule action. Generated bills remain drafts.
The standard Auto Repeat scheduler calculates the next date and handles generation; no second scheduler is installed.
Schedule pause/resume checks source permissions and guards against a second active schedule on the same template.

**Migration required:** Purchase Invoice metadata now enables its existing Auto Repeat/on-recurring support. Build/deploy
the app assets, migrate the site, clear caches, and verify the background scheduler/worker. Test monthly generation,
rollback, fiscal-year boundaries, currency rates, taxes, and permissions on a disposable Frappe 16 site before release.

## ebos branding settings

The workspace uses ebos copy, logo, and favicon. Product publisher/source metadata, email defaults, website
powered-by footer, sample website copy, and app-owned promotional labels have been rebranded.
The trusted `erpnext.ebos.branding.apply_branding` install/migrate hook sets system/site app names, login/site
logo, favicon, splash image, navbar logo, and powered-by text. It removes standard upstream promotional/help
links while keeping custom help entries. It does not expose a public configuration-writing API.

Deploy, run the normal site migration, clear caches, and sign out/in to apply these changes to an existing site.
The migration deliberately applies ebos branding again on later migrations. Existing custom email signatures,
customer website content, external custom-app pages, and hard-coded framework screens require a live-site audit;
they are not globally rewritten by string substitution. Source package names, API routes, CSRF header names,
DocTypes, and open-source copyright/license notices remain intact for compatibility and licensing.

Supported v16 settings were checked against the [login controller](https://github.com/frappe/frappe/blob/version-16/frappe/www/login.py)
and [navbar logo lookup](https://github.com/frappe/frappe/blob/version-16/frappe/core/doctype/navbar_settings/navbar_settings.py).
Live login/Desk branding still needs sandbox verification.

## Default login routing

Fresh System User sessions mark ebos as the home page. A supported `after_request` hook finalizes
successful login JSON after Frappe calculates saved app/workspace defaults. Ordinary login goes to
`/ebos`; explicit same-site deep links remain available. Website users retain portal behavior, and
normal requests to advanced ERPNext or custom apps are not redirected. Existing saved preferences
are not overwritten. The existing customer/supplier session hook is retained.

Deploy the `ebos/version-16` source and clear the site cache, then log out and sign in again to
validate the fresh-session behavior. Local routing tests do not establish live login or SSO compatibility.

## Integrating custom apps

ebos reads `add_to_apps_screen` from each installed app and honors its `has_permission` callback.
ESAFE Reports and ESAFE Project Manager already declare launchers and permission callbacks in their local
sources; they should be discovered when compatible revisions are installed on the same site. Their local
presence alone does not mean they are installed or verified with this Frappe 16 build.

For a custom entry, add the following to the owning app's `hooks.py`:

```python
ebos_workspace_apps = [
	{
		"name": "esafe_project_manager",
		"title": "ESAFE Project Manager",
		"description": "Plan projects, follow tasks, and manage delivery.",
		"route": "/esafe",
		"has_permission": "esafe_project_manager.api.can_access",
	}
]
```

Use the same `name` as the app's standard launcher to customize it rather than duplicate it. Distinct names
can expose multiple permitted entry points. An explicit `doctype` can be used for read authorization instead
of a callback; when both are present, both must permit access. Callbacks take no arguments and return a boolean,
as in Frappe app-launcher declarations. Keep them read-only. Declarations without either authorization policy
are shown only to System Managers. A failed callback fails closed and is logged without breaking other apps.

Only same-site absolute routes are accepted. External URLs, protocol-relative paths, backslashes, control
characters, and links back to `/ebos` are excluded. The destination app must independently authorize its pages
and APIs. Launcher discovery does not grant roles, execute actions, move data, or imply deeper integration.

Future cross-app task/data/action adapters should use a separately reviewed API contract and the owning app's
permissions. Reuse existing ESAFE Project Manager task/calendar/WhatsApp capabilities where compatible, instead
of building competing implementations. Do not automatically install, remove, or migrate another app.

## Checks

Targeted server tests:

```text
bench --site <sandbox> run-tests --module erpnext.ebos.test_api
bench --site <sandbox> run-tests --module erpnext.ebos.test_registry
bench --site <sandbox> run-tests --module erpnext.ebos.test_login
bench --site <sandbox> run-tests --module erpnext.ebos.test_sales
bench --site <disposable-test-site> run-tests --module erpnext.ebos.test_sales_integration
bench --site <sandbox> run-tests --module erpnext.ebos.test_purchases
bench --site <sandbox> run-tests --module erpnext.ebos.test_branding
bench --site <disposable-test-site> run-tests --module erpnext.ebos.test_purchases_integration
bench --site <sandbox> run-tests --module erpnext.ebos.test_accounting
bench --site <disposable-test-site> run-tests --module erpnext.ebos.test_accounting_integration
node --test erpnext/tests/js/ebos_accounting.test.mjs
```

Local UI verification used a synthetic empty-data harness, not a Frappe site. A passing UI harness does not
establish server permission behavior, schema installation, or live integration. Complete the above tests and
the ESAFE Cloud sandbox install/migrate/login checks before production deployment.

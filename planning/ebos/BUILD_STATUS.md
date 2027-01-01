# ebos build status

Updated for Easy Accounting tables, guided sales/purchase journeys and ebos product branding. Implemented locally; not deployed or verified on a Frappe site.

**Product status: incomplete.** The current build includes the workspace, guided sales/purchase journeys and Easy Accounting tables. Custom-app launchers provide access to installed apps. Live validation and the remaining HR, automation and integration phases are still outstanding.

## Completion criteria

| Area | Current evidence | Required before calling it complete |
| --- | --- | --- |
| Default workspace | Staff login routing hooks and 13 passing isolated routing tests | Real Frappe 16 login, logout, portal, and deep-link verification |
| Business overview | Profiles, stage counts, recent records, three home modes, sales journey progress | Real-site validation and equivalent guided views for other departments |
| Core operations | Guided sales and purchase draft preparation, linked records and balances | Real-site acceptance for both journeys |
| Advanced ERPNext | Permission-filtered entry points | Sandbox verification with representative roles and transactions |
| Custom ESAFE apps | Installed-app launcher discovery | Installed compatible apps, tested destinations, then explicit data/action adapters |
| Automation | Planned | Editable ready-made rules, approvals, durable execution history, retries, and duplicate prevention |
| Easy accounting | Six table views, monthly draft schedules, multi-currency display, private receipts, manual payment drafts, banks and GL cash positions | Live scheduler, permissions, ledger and multi-currency acceptance tests; bank/provider connections later |
| HR and payroll | Conditional links to available employee records | Compatible HRMS plus recruitment, employee lifecycle, attendance, claims, advances, payroll, and incentive workflows |
| Communication and AI | Planned | Configured WhatsApp, calendar viewing, employee/customer chat, and approval-aware agent actions |
| Release readiness | Static checks and synthetic UI verification | Cloud build, migration, real permissions/data tests, mobile journeys, and rollback validation |

## Sales journey implementation

Implemented locally:

1. Select a permitted Sales Order and show its linked delivery, invoice, and payment documents.
2. Explain remaining delivery and billing work using existing ERPNext quantities and statuses.
3. Offer only valid, permitted next actions through standard document mappers and validation.
4. Handle partial fulfillment, partial payment, cancelled documents, and missing permissions visibly.
5. Search permitted orders by order/customer, with company scope and pagination; show completed and cancelled orders too.

Actions create standard drafts for review/submission in ERPNext, including partial-payment amount and receipt reference/date.
Settlement progress counts settled visible invoices; it does not calculate cash received. Bank/cash configuration and standard validation remain required.

Next acceptance gate: run the real Frappe 16 integration test covering a 40% delivery, matching invoice, partial payment,
final settlement, linked documents, and remaining delivery action. Verify restricted roles and simultaneous requests on the sandbox.
Purchasing, accounting, HR, and integrations follow the phased plan; they must each meet their own functional acceptance criteria.

## Implemented

- Easy Accounting table workspace with sorting/search/pagination, CSV export, draft notes, per-currency invoice totals,
  manual invoice payment drafts, private transfer receipts, company bank setup/defaults and permitted ledger balances.
- Monthly non-stock expense templates and standard monthly Auto Repeat schedules generating draft bills only.
- GL-backed cash movement/position tables and currency summaries; default finance book, inactive asset bank/cash ledgers,
  opening adjustments and internal-transfer disclosure. See [accounting QA](accounting-qa.md).
- Purchase Order → receipt → supplier bill → payment journey, with supplier search, receiving/billing progress,
  linked documents, partial payments, supplier bill references, hold checks, and draft guards. See [purchase QA](purchase-journey-qa.md).
- ebos workspace copy and default product/email/footer branding. Install/migrate hook applies supported system,
  website/login and navbar branding settings; actual deployment and remaining custom/third-party surface audit are pending.
- `/ebos` app-owned workspace, plus brand metadata, app launcher entry, logo and favicon assets.
- Trading, Retail, and Services profiles with a shared setup form and country selection.
- Business Flow, App Workspace, and My Workspace modes; home mode and theme saved per user.
- Colorful, Premium Light, and Premium Dark themes, responsive layouts, contextual help, search, and creation links.
- Permission-checked business-record reads, company selection, personal assigned tasks, and source-document links.
- Advanced ERPNext entry points. Existing manufacturing, ledger, reports, assets, projects, and detailed forms remain available under their normal permissions.
- Installed custom-app discovery through `add_to_apps_screen`, plus an optional `ebos_workspace_apps` hook. The launcher honors permission callbacks and accepts same-site routes. See the [integration guide](../../erpnext/ebos/README.md).

ESAFE Reports and ESAFE Project Manager already have launcher declarations in their inspected local sources. This does not establish that they are installed or verified with the target Frappe 16 sandbox. No files in those repositories were modified.

## Checks actually performed

- Current combined isolated unit suite: 74 Python tests (20 accounting plus the previous 54) and 3 CSV tests.
  Accounting database/scheduler integration tests are authored, but unexecuted locally because there is no bench/site.
- Accounting browser preview checked sorting, multi-currency labels/totals, payment drafts, templates, schedules/pause/resume,
  bank setup, note editing, private receipt upload/link, CSV download contents, cash-flow summaries, desktop/mobile and dark theme.
- Current combined isolated unit suite: 54 passing tests (18 sales, 21 purchasing, 2 branding, 13 login).
  Both database-backed journey integration modules are authored but unexecuted locally.
- Purchasing browser preview: goods/service/cancelled orders, source links, receipt/bill/payment draft feedback,
  required supplier references, partial amount, validation retry, keyboard close, sales regression, dark theme,
  and mobile 390 × 844. No horizontal overflow or console warnings/errors in checked states.
- Eighteen sales-service unit tests passed locally with isolated Frappe/data-access stubs. Thirteen login tests also pass (31 total).
- Sales UI checked in the in-app browser with synthetic responses at desktop 1265 × 713 and mobile 390 × 844: search/empty states,
  linked records, four progress stages, draft feedback/blocking, required reference, partial amount, readable errors/retry,
  refresh, dark theme, close, and no horizontal overflow. No console warnings/errors observed in the checked states.
- `test_sales_integration.py` is authored but NOT executed: no bench/database site is available. It is not included in the 31 passing unit tests.
- Thirteen login-routing unit tests passed locally using Werkzeug responses and an isolated request-context stub. These cover ordinary staff login, portal/guest isolation, deep links, response guards, and cookie preservation; they do not exercise a running Frappe server or identity provider.
- Ruff lint and format checks on changed/new Python files.
- JavaScript syntax and ESLint checks on the workspace script.
- Prettier formatting for the workspace assets and settings schema.
- Python AST, settings JSON, and the repository PostgreSQL static compatibility guard.
- `git diff --check`.
- In-app browser verification at desktop 1488 × 1058 and mobile 390 × 844, using a synthetic empty-data test server.
- Mode switching; saved mode/theme after reload in the harness; all themes; Trading/Services flow changes; app search without focus loss; setup validation and saving; mobile drawer and close control; no horizontal overflow; no browser console warnings/errors in the checked state.
- Custom ESAFE app labels/search/links and advanced ERPNext links, using synthetic launcher responses based on the inspected declarations. Destination apps themselves were not run.

Eighteen targeted server tests are authored in `erpnext/ebos/test_api.py` and `test_registry.py`, including v16-compatible default-home routing. They have not executed: this Windows checkout has no Frappe bench or database site. Run them after sandbox installation and migration; lint and a UI harness do not verify server permissions or database behavior.

## Frappe 16 target

The active branch is `ebos/version-16`, based on upstream ERPNext 16.64.2 (`0ff50b0e62`). The earlier development build remains on `develop`. The ebos workspace was carried onto the v16 baseline; the v17-only Studio supplier-portal hook/import was removed and website users retain standard framework portal routing.

The manifest now declares Frappe >=16.0.0,<17.0.0, as requested. This broadens the upstream baseline's minimum of 16.60.0; compatibility with earlier 16.x releases is not yet verified. Python 3.14+ remains an upstream requirement of this current v16 baseline. The cloud App Sources must use compatible v16 sources; live install/migration remains unverified.

## Visual verification

Compared the generated primary-screen concept and final browser screenshot using `view_image` in the same QA pass. Reviewed layout, primary copy, typography, lime/black/white palette, icons, spacing, and responsive behavior.

| Item | Outcome |
| --- | --- |
| Sidebar and hierarchy | Dark left rail, lime selection, white main canvas retained |
| Primary copy | Heading, subtitle, and three mode labels match the concept |
| Typography | Increased desktop type and control sizes after initial comparison |
| Flow stages | Six Trading stages, corresponding icons, counts, and source actions |
| Lower sections | Work queue, setup guidance, and contextual help retained |
| Mobile | Vertical flow and accessible drawer; no horizontal overflow |

Fixed search input replacement during typing and off-canvas navigation visibility/focus. Added a mobile close action. Intentional differences: actual counts instead of illustrative dashes, synthetic company/user identifiers in QA, extra permission/help controls, a creation dialog, and the subsequently requested custom-app/advanced sections. Desktop density and the production vector lettering are adapted from the concept rather than pixel-identical reproductions.

The concept and screenshots are local supporting artifacts under the Codex generated-images and visualization folders; they are not runtime dependencies or embedded UI screenshots.

## Remaining milestones and blockers

The general automation engine, payroll/incentives, WhatsApp, AI, Google Calendar, and payment-provider connections are not implemented. Monthly expense drafts now use the existing recurrence engine. The remaining phased scope stays in the implementation plan.

Next required input: ESAFE Cloud dashboard URL and sandbox access. Verify the deployed builder/dependency versions, register compatible app sources, build a dedicated Release Group, install/migrate the sandbox, run the targeted tests, and validate actual login, permissions, custom-app compatibility, and database results before production promotion.

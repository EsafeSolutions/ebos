# Easy Accounting implementation and verification

Target: `ebos/version-16`, current v16 baseline. Frappe dependency range remains >=16.0.0,<17.0.0.
The code uses existing transaction/GL/File APIs and Auto Repeat. Compatibility with early v16 minor releases is unverified.

## Delivered locally

- Six native table views: supplier bills, customer invoices, payments/receipts, banks, monthly expenses and cash flow.
- Permission-aware company scope, document search/sorting, 40-row pagination, shown-row CSV export, sticky headers/actions,
  per-currency displayed-row invoice totals and draft-note editing with stale-write protection.
- Manual partial/full invoice payment drafts using a selected bank/cash ledger. References and dates are required.
  Supplier holds, source state, company/account validity and existing drafts are checked server-side. No payment provider is called.
- Private transfer receipt attachments (PDF/PNG/JPEG, up to 5 MB), with parent write/File create checks, file-size/header/extension
  validation and normal private-file authorization. This is not malware scanning or proof of payment.
- Bank registration, company account linking, masked numbers, default selection and permission-filtered ledger balances.
- Non-stock expense draft templates, explicit monthly schedules, pause/resume and draft-only generation via the existing scheduler.
  Purchase Invoice metadata enables its existing Auto Repeat support. Templates must remain clean drafts.
- Asset bank/cash GL movement and position reporting, separate account currencies, inactive historical ledgers,
  opening adjustments and default-finance-book filtering. Internal transfers are included in gross movements.

Advanced forms still handle posting/approvals, ledger creation, unallocated payments, cash/internal transfers, taxes,
complex allocations and bank reconciliation. Existing payments from those sources appear in the tracking table.
Bank feeds, provider transfers, cash forecasting, batch spreadsheet writes and formula-driven ledger edits are not implemented.

## Local checks and evidence

- 74 isolated Python unit tests pass: 20 accounting, 18 sales, 21 purchasing, 2 branding, 13 login.
  Framework/data-access stubs do not establish database, permission-query or ledger correctness on a real site.
- 3 Node tests cover CSV formula-prefix neutralization, delimiter/quote/newline escaping and numeric/null values.
- Browser used a temporary synthetic-response server serving the production assets. Synthetic rows are not shipped.
- Exercised sorting/aria-sort, payment review links, foreign-currency expense form, monthly schedule next-date feedback,
  pause/resume, company bank account creation, draft note editing, private receipt upload and displayed private link,
  cash-flow currency sections and actual CSV download contents.
- Desktop checked at 1488 × 1058; mobile at 390 × 844. Mobile document width 375px stayed within viewport; the worksheet
  region was 303px wide with its own 1240px content scroll. Inputs computed to 16px. Dark theme kept the same controls.
- No console errors/warnings were observed in checked browser states. ebos-only visible copy was checked.
- Python Ruff/format, JavaScript syntax/ESLint/Prettier, JSON parsing, PostgreSQL static guard and whitespace checks passed locally.

## Visual evidence

Extended the established ebos design system rather than introducing a new UI framework. The user requested a native
spreadsheet-style application surface; there is no separate approved raster concept for this worksheet.
Compare the existing `desktop.jpg` baseline and `accounting-table-desktop.jpg` with `view_image` in the same QA pass.
Session visualization folder also contains `accounting-cashflow-desktop.jpg` and `accounting-mobile.jpg`.

| Point | Check/result |
| --- | --- |
| Palette and assets | Existing ebos logo and lime/black/white/dark tokens retained |
| Hierarchy | Existing shell and page title; removed duplicate visible title inside worksheet |
| Tables | Native headings/row headers, sticky headers, pinned actions and contained horizontal scroll |
| Typography | Tabular amount columns, existing type hierarchy, 16px mobile inputs |
| Forms | Native labeled controls, required values, status/error regions and draft-review links |
| Copy | Only ebos product branding; new accounting labels intentionally added for requested functions |

Fixed worksheet spacing, action-column visibility, source-note feedback and CSV total-scope wording during QA.
This is comparison against the established design system, not pixel identity to an unprovided worksheet mockup.

## Sandbox acceptance — not executed locally

There is no local Frappe bench/database site. Deploy/build assets, migrate Purchase Invoice metadata, clear caches,
then run on a disposable v16 test site:

```text
bench --site <test-site> run-tests --module erpnext.ebos.test_accounting
bench --site <test-site> run-tests --module erpnext.ebos.test_accounting_integration
node --test erpnext/tests/js/ebos_accounting.test.mjs
```

Integration tests are authored for a clean expense template, actual recurring draft creation without supplier-reference
copying/GL posting, pause and private file storage. They have not run. Verify scheduler/worker execution and failure recovery,
taxes/cost centres, fiscal-year boundaries, currencies/exchange rates, partial payment allocations, duplicate requests,
restricted roles/companies/accounts, finance books, opening/closing balance reconciliation, bank defaults and private-file access.
Confirm the template is kept as a draft and generated bills get real references before posting.

Relevant v16 implementation references:
[Auto Repeat](https://github.com/frappe/frappe/blob/version-16/frappe/automation/doctype/auto_repeat/auto_repeat.py),
[File](https://github.com/frappe/frappe/blob/version-16/frappe/core/doctype/file/file.py).

Live deployment, transaction results, job idempotency, remote storage/mail rendering and full-site branding remain unverified.

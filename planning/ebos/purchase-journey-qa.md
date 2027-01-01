# Purchase journey and ebos branding verification

Target: `ebos/version-16`, current ERPNext 16.64.2 source. The manifest still declares Frappe >=16.0.0,<17.0.0;
early v16 minor releases are not verified. No v17 API dependency was introduced.

## Functional result

Purchase order/supplier search is company scoped, permission filtered, and paginated. Goods orders offer
receipt drafts and bills from submitted receipts; non-stock service-only orders offer direct bills.
Stock/fixed-asset receiving, subcontracting, supplier-direct delivery, returns, and rejected quantities retain
their standard business rules. Subcontracting/supplier-direct preparation is intentionally routed to advanced forms.

Receiving and billing percentages come from the order. Payment progress counts settled visible non-return bills,
not money transferred. Bill totals and outstanding amounts retain their distinct invoice/account currencies.
The supplier's actual bill number/date and payment reference/date are required, with partial payment support.
Held bills cannot prepare payments before release. Preparing drafts never submits documents or initiates bank transfers.

Source-row locks and repeated draft/state checks guard ebos preparation. Hidden drafts are indicated without identifiers.
This does not establish global idempotency across Desk, imports, external apps, or unsynchronized integration jobs.

## Local checks

- 54 isolated unit tests pass: 18 sales, 21 purchasing, 2 branding, 13 login. Database access and request context are stubbed.
- Browser preview served the production JS/CSS with temporary synthetic data. No synthetic records are shipped.
- Checked selection from launcher, business stage and purchasing queue; supplier labels; goods/service/cancelled journeys;
  required bill details; receipt/bill/payment draft feedback; repeat blocking; partial amount; public validation errors/retry;
  source links; refresh; Escape/close; sales regression; and dark theme.
- Desktop 1280 × 720; mobile 390 × 844. Mobile document width 390px and dialog client/scroll width both 339px.
  Progress labels use tabular numbers; mobile form inputs declare 16px. No checked state had console warnings/errors.
- Visible text in the checked ebos journey contains no upstream product branding. Technical CSRF/asset/API identifiers remain.

## Visual comparison

Extended the existing workspace and sales journey design. There is no separate approved purchase-dialog concept.
Compared the existing sales desktop baseline and new purchase desktop capture in `view_image`.
Session visualization files: `sales-journey-desktop.jpg`, `purchase-journey-desktop.jpg`, `purchase-journey-mobile.jpg`.

| Point | Outcome |
| --- | --- |
| Palette | Existing lime/black/white and dark theme tokens retained |
| Layout | Four-stage progress and standard document rows retained |
| Typography | Existing dialog hierarchy retained; numeric progress uses tabular figures |
| Controls | Native forms, labeled required fields and source/draft links retained |
| Mobile | Progress/forms stack; no horizontal overflow; 16px input text |
| Copy/assets | ebos logo/icons reused; purchase/supplier terminology added; upstream workspace product copy removed |

Fixed incorrect shared sales title and missing supplier labels found in the first browser pass.
The screenshot documents an existing-draft state; disabled actions explain that those drafts need review.
This is a design-system comparison, not a claim of pixel identity to an unprovided purchase mockup.

## Branding migration

Install/migrate applies ebos system/site app names, login/site logo, favicon, splash, navbar logo and powered-by text.
Standard upstream promotional/help links are removed; custom links remain. Default email/footer metadata and new-install
sample content are rebranded. Original source notices, package names and framework APIs are retained.

Existing customer content/email signatures and third-party app/framework screens have not been exhaustively audited.
Actual login, advanced Desk, template resolution, and mail rendering must be checked after migration. No live branding change is claimed.

## Remaining real-site acceptance

Run on a disposable test site after deployment/migration:

```text
bench --site <test-site> run-tests --module erpnext.ebos.test_purchases
bench --site <test-site> run-tests --module erpnext.ebos.test_branding
bench --site <test-site> run-tests --module erpnext.ebos.test_purchases_integration
```

The integration test is authored but unexecuted locally because there is no Frappe bench/database site. It covers a 40%
receipt, supplier bill, half payment, final settlement, payment direction/linkage and remaining receiving action.
Also verify restricted roles/companies, holds/release dates, returns, rejected goods, multi-order receipts, currencies,
payment terms, approvals, concurrent preparation, login/Desk/email branding, cache refresh and rollback on the cloud sandbox.

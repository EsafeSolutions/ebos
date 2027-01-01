# Sales journey verification

Branch: `ebos/version-16`, ERPNext 16.64.2 baseline. No Frappe 17 dependency introduced.

## Implemented behavior

Order/customer search is paginated and filtered by selected company and existing Sales Order permissions.
The journey reads maintained delivery/billing percentages, permitted linked documents, invoice balances,
and available draft actions. It never submits documents or initiates a bank transfer.

Goods invoice from submitted Delivery Notes; orders configured to skip delivery notes can invoice directly.
The selected delivery/invoice can span other orders: the UI explains that actions use the full source document.
Payment drafts take an actual reference/date and a positive amount no greater than invoice outstanding,
in party-account currency. Standard ERPNext mappers, validation, approvals, and ledgers remain authoritative.

## Local evidence

- 18 sales service tests pass with data-access and request-context stubs; 13 login tests also pass.
- Ruff lint/format, JavaScript syntax, ESLint, Python AST, PostgreSQL static guard, and diff whitespace checked.
- In-app browser used a temporary synthetic-response server serving the production workspace assets.
  No synthetic records or preview server are shipped as runtime dependencies.
- Desktop 1265 × 713 and mobile 390 × 844 checked. Order search, no results, opening from queue,
  linked document URLs, draft feedback/blocking, required payment reference, partial amount,
  readable validation errors, retry, refresh, close, and dark theme exercised.
- Mobile dialog scroll width equals its client width (324px); document width remains within viewport.
  No console warnings/errors observed in the checked states.

## Visual comparison

This functional extension uses the existing approved ebos workspace design; there is no separate approved
mockup for the new journey dialog. Compared the prior desktop baseline and the new desktop capture using
`view_image`. Screenshots are under the session's `ebos-build` visualization directory:
`desktop.jpg`, `sales-journey-desktop.jpg`, and `sales-journey-mobile.jpg`.

| Point | Evidence and outcome |
| --- | --- |
| Palette | Existing lime buttons, white surfaces, dark text, and shared dark theme retained |
| Typography | Existing dialog heading and button styles reused; 23px dialog heading verified |
| Layout | Existing modal/row patterns extended with a four-column progress section on desktop |
| Responsive behavior | Progress and payment fields stack on phone; dialog scrolls without horizontal overflow |
| Assets/icons | Existing ebos logo and shared link/arrow icons reused; no new decorative assets |
| Copy | Existing home headings preserved; Sales journeys launcher and requested journey/action copy intentionally added |

Fixed the modal width override, payment reference validation, currency labeling, and retry state during QA.
The baseline screenshot is 1488 × 1058; the new desktop check used the current 1265 × 713 viewport.
This is a design-system comparison and functional QA, not a claim of pixel identity to an unprovided journey mockup.

## Required Frappe 16 sandbox acceptance

`test_sales_integration.py` is authored but has not run locally: there is no bench/database site.
Run on a disposable test site with ERPNext test records:

```text
bench --site <test-site> run-tests --module erpnext.ebos.test_sales
bench --site <test-site> run-tests --module erpnext.ebos.test_sales_integration
```

The integration test creates stock and an order, prepares a draft delivery, blocks a duplicate,
submits a 40% delivery, invoices it, verifies billing progress, prepares/submits a partial receipt,
then settles the remainder and checks the payment links and remaining delivery action.

Also verify limited-role/company visibility, service orders, cancelled/returned documents,
multi-order deliveries/invoices, multi-currency accounts, bank configuration errors, payment terms,
workflow approvals, and simultaneous preparation requests. Source locks serialize ebos preparation;
external/Desk creation does not participate in a universal draft idempotency protocol.

Full-site and ledger correctness, concurrency behavior, cloud deployment, and compatibility with
early Frappe 16 minor releases remain unverified. Local mock tests and screenshots do not replace them.

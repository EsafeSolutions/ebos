# ebos build status

Updated 30 December 2026. Implemented locally; not deployed or verified on a Frappe site.

## Implemented

- `/ebos` app-owned workspace, plus brand metadata, app launcher entry, logo and favicon assets.
- Trading, Retail, and Services profiles with a shared setup form and country selection.
- Business Flow, App Workspace, and My Workspace modes; home mode and theme saved per user.
- Colorful, Premium Light, and Premium Dark themes, responsive layouts, contextual help, search, and creation links.
- Permission-checked business-record reads, company selection, personal assigned tasks, and source-document links.
- Advanced ERPNext entry points. Existing manufacturing, ledger, reports, assets, projects, and detailed forms remain available under their normal permissions.
- Installed custom-app discovery through `add_to_apps_screen`, plus an optional `ebos_workspace_apps` hook. The launcher honors permission callbacks and accepts same-site routes. See the [integration guide](../../erpnext/ebos/README.md).

ESAFE Reports and ESAFE Project Manager already have launcher declarations in their inspected local sources. This does not establish that they are installed or verified with the target Frappe 16 sandbox. No files in those repositories were modified.

## Checks actually performed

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

The automation engine, recurring expense screens, payroll/incentives, WhatsApp, AI, Google Calendar, and payment-provider connections are not implemented by this workspace foundation. Their original phased scope remains in the implementation plan.

Next required input: ESAFE Cloud dashboard URL and sandbox access. Verify the deployed builder/dependency versions, register compatible app sources, build a dedicated Release Group, install/migrate the sandbox, run the targeted tests, and validate actual login, permissions, custom-app compatibility, and database results before production promotion.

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

The current implementation provides the workspace foundation and document entry points. Advanced transactions
remain in their full ERPNext forms. New automation, recurring expense screens, payroll/incentives, and external
WhatsApp/AI/calendar/payment providers are later milestones, not completed integrations.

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
```

Local UI verification used a synthetic empty-data harness, not a Frappe site. A passing UI harness does not
establish server permission behavior, schema installation, or live integration. Complete the above tests and
the ESAFE Cloud sandbox install/migrate/login checks before production deployment.

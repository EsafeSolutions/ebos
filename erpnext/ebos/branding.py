# Copyright (c) 2026, ESAFE and contributors
# License: GNU General Public License v3. See license.txt

"""Apply product presentation via supported settings, without renaming framework APIs."""

import frappe

LOGO = "/assets/erpnext/ebos/logo.svg"
ICON = "/assets/erpnext/ebos/icon.svg"


def apply_branding():
	"""Trusted install/migrate hook. Deliberately not exposed as a user-callable API."""
	settings = {
		"System Settings": {"app_name": "ebos"},
		"Website Settings": {
			"app_name": "ebos",
			"app_logo": LOGO,
			"favicon": ICON,
			"splash_image": LOGO,
			"brand_html": f'<img src="{LOGO}" alt="ebos" width="139" height="49">',
			"footer_powered": "Powered by ebos",
		},
		"Navbar Settings": {"app_logo": ICON},
	}
	for doctype, values in settings.items():
		doc = frappe.get_single(doctype)
		changed = False
		for field, value in values.items():
			if doc.meta.has_field(field) and doc.get(field) != value:
				doc.set(field, value)
				changed = True
		if doctype == "Navbar Settings":
			for field in ("help_dropdown", "settings_dropdown"):
				rows = doc.get(field) or []
				kept = [
					row
					for row in rows
					if not (
						row.is_standard
						and any(
							token in f"{row.item_label} {row.route}".lower()
							for token in ("frappe", "erpnext")
						)
					)
				]
				if len(kept) != len(rows):
					doc.set(field, kept)
					changed = True
		if changed:
			doc.save(ignore_permissions=True)
	frappe.clear_cache()

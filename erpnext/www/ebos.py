# Copyright (c) 2026, ESAFE and contributors
# License: GNU General Public License v3. See license.txt

import frappe
import frappe.sessions

from erpnext.ebos.api import check_access

no_cache = 1


def get_context(context):
	if frappe.session.user == "Guest":
		frappe.local.flags.redirect_location = "/login?redirect-to=%2Febos"
		raise frappe.Redirect
	check_access()
	context.no_cache = 1
	context.asset_version = frappe.utils.get_build_version()
	context.ebos_boot = (
		frappe.as_json(
			{
				"csrf_token": frappe.sessions.get_csrf_token(),
				"user": frappe.session.user,
				"full_name": frappe.get_cached_value("User", frappe.session.user, "full_name"),
			}
		)
		.replace("<", "\\u003c")
		.replace(">", "\\u003e")
		.replace("&", "\\u0026")
	)

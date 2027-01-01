# Copyright (c) 2026, ESAFE and contributors
# License: GNU General Public License v3. See license.txt

import frappe
import frappe.sessions

from erpnext.ebos.recruitment import public_jobs

no_cache = 1


def get_context(context):
	context.no_cache = 1
	context.jobs = public_jobs()
	context.privacy_notice = frappe.get_single("Ebos Settings").get("recruitment_privacy_notice") or ""
	context.csrf_token = frappe.sessions.get_csrf_token()
	context.asset_version = frappe.utils.get_build_version()

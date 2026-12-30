# Copyright (c) 2026, ESAFE and contributors
# License: GNU General Public License v3. See license.txt

from urllib.parse import unquote, urlsplit

import frappe
from frappe import _


def _local_route(value):
	if not isinstance(value, str):
		return None
	decoded = unquote(value)
	if not decoded.startswith("/") or decoded.startswith("//") or "\\" in decoded:
		return None
	if any(ord(char) < 32 for char in decoded):
		return None
	parsed = urlsplit(decoded)
	if parsed.scheme or parsed.netloc or parsed.path.rstrip("/") == "/ebos":
		return None
	return value


def _permitted(entry):
	"""Use the owning app's permission policy; never infer access from its label."""
	callback = entry.get("has_permission")
	doctype = entry.get("doctype")
	if callback:
		if not isinstance(callback, str) or not frappe.get_attr(callback)():
			return False
	if doctype and not (
		isinstance(doctype, str)
		and frappe.db.exists("DocType", doctype)
		and frappe.has_permission(doctype, "read")
	):
		return False
	if not callback and not doctype:
		# Older app declarations without a policy are discoverable by administrators only.
		return "System Manager" in frappe.get_roles()
	return True


def get_workspace_apps():
	"""Discover installed apps through supported hooks, with optional ebos-specific entries."""
	apps = {}
	for app in frappe.get_installed_apps():
		if app in ("frappe", "erpnext"):
			continue
		entries = [
			*frappe.get_hooks("add_to_apps_screen", app_name=app),
			*frappe.get_hooks("ebos_workspace_apps", app_name=app),
		]
		for entry in entries:
			if not isinstance(entry, dict):
				continue
			key = f"{app}:{entry.get('name') or app}"
			try:
				route = _local_route(entry.get("route"))
				if not route or not _permitted(entry):
					# An ebos-specific declaration can revoke the fallback launcher entry.
					apps.pop(key, None)
					continue
				apps[key] = {
					"key": key,
					"app": app,
					"label": _(str(entry.get("title") or entry.get("label") or app)),
					"description": str(entry.get("description") or _("Open the connected app.")),
					"route": route,
				}
			except Exception:
				apps.pop(key, None)
				frappe.log_error(title=f"ebos app registration failed: {app}")
	return sorted(apps.values(), key=lambda item: (item["label"].casefold(), item["key"]))

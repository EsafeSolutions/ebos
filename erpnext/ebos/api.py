# Copyright (c) 2026, ESAFE and contributors
# License: GNU General Public License v3. See license.txt

import frappe
from frappe import _
from frappe.utils import cint, strip_html

from erpnext.ebos.registry import get_workspace_apps

PROFILES = ("Trading", "Retail", "Services")
MODES = ("flow", "apps", "role")
THEMES = ("colorful", "light", "dark")
ADVANCED_APPS = (
	("Manufacturing", "Work Order", "box"),
	("Assets", "Asset", "box"),
	("Projects", "Project", "check"),
	("Quality", "Quality Inspection", "check"),
	("Subcontracting", "Subcontracting Order", "cart"),
	("Reports", "Report", "file"),
	("Full accounting", "Account", "calculator"),
	("Stock ledger", "Stock Ledger Entry", "box"),
)
MODULES = (
	("sales", "Sales", "Sales Order", "tag", "customer"),
	("purchasing", "Purchasing", "Purchase Order", "cart", "supplier"),
	("stock", "Stock", "Stock Entry", "box", "stock_entry_type"),
	("accounting", "Accounting", "Sales Invoice", "calculator", "customer"),
	("people", "People", "Employee", "users", "employee_name"),
	("tasks", "Tasks", "Task", "check", "subject"),
	("receiving", "Receiving", "Purchase Receipt", "box", "supplier"),
	("delivery", "Delivery", "Delivery Note", "truck", "customer"),
	("payments", "Payments", "Payment Entry", "card", "party"),
)


def get_home_page(user):
	if user != "Guest" and frappe.get_cached_value("User", user, "user_type") == "System User":
		return "ebos"
	return None


def check_access():
	if (
		frappe.session.user == "Guest"
		or frappe.get_cached_value("User", frappe.session.user, "user_type") != "System User"
	):
		frappe.throw(_("Log in with a system user account to access ebos."), frappe.PermissionError)


def _settings():
	# This small, non-secret site configuration is available to authenticated desk users.
	settings = frappe.get_single("Ebos Settings")
	settings.check_permission("read")
	profiles = [profile for profile in PROFILES if cint(settings.get(f"enable_{profile.lower()}"))]
	profiles = profiles or ["Trading"]
	return {
		"profiles": profiles,
		"default_profile": settings.default_profile if settings.default_profile in profiles else profiles[0],
		"country": settings.country or "",
	}


def _readable(doctype):
	return bool(frappe.db.exists("DocType", doctype) and frappe.has_permission(doctype, "read"))


@frappe.whitelist()
def get_workspace(company=None):
	check_access()
	if company is not None and not isinstance(company, str):
		frappe.throw(_("Select a valid company."))
	companies = (
		frappe.get_list("Company", fields=["name", "default_currency"], order_by="name", limit_page_length=0)
		if _readable("Company")
		else []
	)
	allowed_companies = {row.name for row in companies}
	if company and company not in allowed_companies:
		frappe.throw(_("You do not have access to this company."), frappe.PermissionError)
	company = company or (companies[0].name if companies else None)
	settings = _settings()
	modules = []
	for key, label, doctype, icon, party_field in MODULES:
		if not _readable(doctype):
			continue
		filters = {}
		meta = frappe.get_meta(doctype)
		if company and meta.has_field("company"):
			filters["company"] = company
		if meta.is_submittable:
			filters["docstatus"] = ["<", 2]
		if meta.has_field("status") and key not in ("people", "payments", "stock"):
			filters["status"] = ["not in", ["Closed", "Completed", "Cancelled", "Paid"]]
		fields = ["name", "modified"]
		fields += [field for field in ("status", party_field) if meta.has_field(field)]
		rows = frappe.get_list(
			doctype, filters=filters, fields=fields, order_by="modified desc", limit_page_length=6
		)
		# get_list, including aggregates, applies document/user permissions. Do not use db.count here.
		count = frappe.get_list(
			doctype, filters=filters, fields=[{"COUNT": "name", "as": "total"}], limit_page_length=1
		)
		modules.append(
			{
				"key": key,
				"label": _(label),
				"doctype": doctype,
				"icon": icon,
				"count": cint(count[0].total) if count else 0,
				"records": rows,
				"party_field": party_field,
				"can_create": bool(frappe.has_permission(doctype, "create")),
			}
		)
	preferences = {key: frappe.defaults.get_user_default(f"ebos_{key}") for key in ("mode", "theme")}
	preferences["mode"] = (
		preferences["mode"]
		if preferences["mode"] in MODES
		else {"Trading": "flow", "Retail": "apps", "Services": "role"}[settings["default_profile"]]
	)
	preferences["theme"] = preferences["theme"] if preferences["theme"] in THEMES else "colorful"
	return {
		"companies": companies,
		"easy_accounting": any(
			_readable(dt)
			for dt in ("Sales Invoice", "Purchase Invoice", "Payment Entry", "Bank Account", "GL Entry")
		),
		"company": company,
		"settings": settings,
		"preferences": preferences,
		"modules": modules,
		"connected_apps": get_workspace_apps(),
		"advanced_apps": [
			{"label": _(label), "doctype": doctype, "icon": icon}
			for label, doctype, icon in ADVANCED_APPS
			if _readable(doctype)
		],
		"can_configure": bool(frappe.has_permission("Ebos Settings", "write")),
		"tasks": _tasks(),
	}


def _tasks():
	if not _readable("ToDo"):
		return []
	tasks = frappe.get_list(
		"ToDo",
		filters={"allocated_to": frappe.session.user, "status": "Open"},
		fields=["name", "description", "date", "reference_type", "reference_name"],
		order_by="date asc, modified desc",
		limit_page_length=12,
	)
	for task in tasks:
		task.description = strip_html(task.description or "")
	return tasks


@frappe.whitelist(methods=["POST"])
def save_preferences(mode=None, theme=None):
	check_access()
	for value, choices in ((mode, MODES), (theme, THEMES)):
		if value is not None and value not in choices:
			frappe.throw(_("Invalid workspace preference."))
	for key, value in (("mode", mode), ("theme", theme)):
		if value is not None:
			frappe.defaults.set_user_default(f"ebos_{key}", value)
	return {"mode": mode, "theme": theme}


@frappe.whitelist()
def get_setup():
	check_access()
	doc = frappe.get_single("Ebos Settings")
	doc.check_permission("write")
	return {
		**_settings(),
		"countries": frappe.get_list("Country", pluck="name", order_by="name", limit_page_length=0),
	}


@frappe.whitelist(methods=["POST"])
def save_setup(profiles, default_profile, country=None):
	check_access()
	doc = frappe.get_single("Ebos Settings")
	doc.check_permission("write")
	if country is not None and not isinstance(country, str):
		frappe.throw(_("Select a valid country."))
	profiles = frappe.parse_json(profiles) if isinstance(profiles, str) else profiles
	if not isinstance(profiles, list) or not profiles or any(p not in PROFILES for p in profiles):
		frappe.throw(_("Select valid business profiles."))
	if default_profile not in profiles:
		frappe.throw(_("The starting profile must be enabled."))
	if country:
		frappe.get_doc("Country", country).check_permission("read")
	for profile in PROFILES:
		doc.set(f"enable_{profile.lower()}", int(profile in profiles))
	doc.default_profile = default_profile
	doc.country = country or None
	doc.save()
	return _settings()

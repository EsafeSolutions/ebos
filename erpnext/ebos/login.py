# Copyright (c) 2026, ESAFE and contributors
# License: GNU General Public License v3. See license.txt

from urllib.parse import unquote, urlsplit

DEFAULT_HOME = "/ebos"
FRAMEWORK_HOMES = frozenset(("", "/app", "/app/home", "/desk", "/desk/home", "/apps"))


def on_session_creation(login_manager):
	"""Mark a new authenticated staff session without changing saved user preferences."""
	import frappe

	user = getattr(login_manager, "user", None)
	if not user or user == "Guest" or user != frappe.session.user:
		return
	if frappe.get_cached_value("User", user, "user_type") != "System User":
		return
	frappe.flags.ebos_login = True
	frappe.flags.home_page = "ebos"


def login_destination(redirect_to=None):
	"""Keep an explicit same-site deep link; use ebos for an ordinary login."""
	if not isinstance(redirect_to, str):
		return DEFAULT_HOME
	decoded = unquote(redirect_to)
	if not decoded.startswith("/") or decoded.startswith("//") or "\\" in decoded:
		return DEFAULT_HOME
	if any(ord(char) < 32 for char in decoded):
		return DEFAULT_HOME
	try:
		parsed = urlsplit(decoded)
	except ValueError:
		return DEFAULT_HOME
	if parsed.scheme or parsed.netloc:
		return DEFAULT_HOME
	if parsed.path.rstrip("/") in FRAMEWORK_HOMES and not (parsed.query or parsed.fragment):
		return DEFAULT_HOME
	return redirect_to


def after_request(response, request=None):
	"""Finalize successful login JSON after Frappe has calculated its default app route.

	The session hook runs before LoginManager.set_user_info, which can overwrite home_page.
	The response hook handles that final value without replacing Frappe's login UI or auth code.
	Resumed sessions, ordinary API requests, failed authentication and website users are untouched.
	"""
	import frappe

	if not getattr(frappe.flags, "ebos_login", False):
		return
	if response is None or response.status_code != 200 or not response.is_json:
		return
	data = response.get_json(silent=True)
	if not isinstance(data, dict) or data.get("message") != "Logged In":
		return
	data["home_page"] = login_destination(data.get("redirect_to"))
	response.set_data(frappe.as_json(data))

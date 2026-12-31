# Copyright (c) 2026, ESAFE and contributors
# License: GNU General Public License v3. See license.txt

import json
import sys
import unittest
from types import SimpleNamespace
from unittest.mock import Mock, patch

from werkzeug.wrappers import Response

from erpnext.ebos import login


class TestEbosLogin(unittest.TestCase):
	"""Request-routing unit tests; no database or live identity provider is required."""

	def setUp(self):
		self.frappe = SimpleNamespace(
			flags=SimpleNamespace(),
			session=SimpleNamespace(user="staff@example.test"),
			get_cached_value=Mock(return_value="System User"),
			as_json=json.dumps,
		)
		self.fake_frappe = patch.dict(sys.modules, {"frappe": self.frappe})
		self.fake_frappe.start()
		self.addCleanup(self.fake_frappe.stop)

	def session_created(self):
		login.on_session_creation(SimpleNamespace(user=self.frappe.session.user))

	def response(self, payload, status=200):
		return Response(json.dumps(payload), status=status, mimetype="application/json")

	def test_new_staff_session_marks_default_home(self):
		self.session_created()
		self.assertTrue(self.frappe.flags.ebos_login)
		self.assertEqual(self.frappe.flags.home_page, "ebos")

	def test_website_session_keeps_portal_behavior(self):
		self.frappe.get_cached_value.return_value = "Website User"
		self.session_created()
		response = self.response({"message": "No App", "home_page": "/orders"})
		login.after_request(response)
		self.assertFalse(getattr(self.frappe.flags, "ebos_login", False))
		self.assertEqual(response.get_json()["home_page"], "/orders")

	def test_guest_does_not_get_login_marker(self):
		self.frappe.session.user = "Guest"
		self.session_created()
		self.frappe.get_cached_value.assert_not_called()

	def test_mismatched_login_identity_is_ignored(self):
		login.on_session_creation(SimpleNamespace(user="someone-else@example.test"))
		self.frappe.get_cached_value.assert_not_called()

	def test_final_login_route_overrides_saved_app_and_workspace_defaults(self):
		self.session_created()
		for home in ("/desk", "/desk/home", "/apps", "/esafe", "/desk/workspaces/Accounts"):
			with self.subTest(home=home):
				response = self.response({"message": "Logged In", "home_page": home, "full_name": "Staff"})
				login.after_request(response)
				self.assertEqual(response.get_json()["home_page"], "/ebos")
				self.assertEqual(response.get_json()["full_name"], "Staff")

	def test_cached_explicit_deep_link_is_preserved(self):
		self.session_created()
		for target in (
			"/desk/sales-order/SO-001",
			"/esafe#/tasks",
			"/esafe-reports?v=1",
			"/app#Form/Task/TASK-1",
		):
			with self.subTest(target=target):
				response = self.response(
					{"message": "Logged In", "home_page": "/desk", "redirect_to": target}
				)
				login.after_request(response)
				self.assertEqual(response.get_json()["home_page"], target)

	def test_framework_landing_redirects_use_ebos(self):
		for target in (None, "", "/", "/desk", "/desk/", "/app/home", "/apps"):
			with self.subTest(target=target):
				self.assertEqual(login.login_destination(target), "/ebos")

	def test_external_or_unsafe_targets_do_not_become_home(self):
		for target in (
			"https://example.test",
			"//example.test",
			"/%2fexample.test",
			"/\\example.test",
			"/x%0ay",
			1,
		):
			with self.subTest(target=target):
				self.assertEqual(login.login_destination(target), "/ebos")

	def test_resumed_session_and_normal_requests_are_untouched(self):
		response = self.response({"message": "Logged In", "home_page": "/desk"})
		before = response.get_data()
		login.after_request(response)
		self.assertEqual(response.get_data(), before)

	def test_failed_authentication_is_untouched(self):
		self.session_created()
		response = self.response({"message": "Invalid credentials", "home_page": "/login"}, status=401)
		before = response.get_data()
		login.after_request(response)
		self.assertEqual(response.get_data(), before)

	def test_non_login_api_response_is_untouched(self):
		self.session_created()
		response = self.response({"message": {"company": "Example"}})
		before = response.get_data()
		login.after_request(response)
		self.assertEqual(response.get_data(), before)

	def test_advanced_workspace_html_is_not_redirected(self):
		self.session_created()
		response = Response("<html>Advanced workspace</html>", mimetype="text/html")
		before = response.get_data()
		login.after_request(response)
		self.assertEqual(response.get_data(), before)

	def test_authentication_cookies_are_preserved(self):
		self.session_created()
		response = self.response({"message": "Logged In", "home_page": "/desk"})
		response.set_cookie("sid", "test-session-only", httponly=True)
		before = response.headers.getlist("Set-Cookie")
		login.after_request(response)
		self.assertEqual(response.headers.getlist("Set-Cookie"), before)
		self.assertEqual(int(response.headers["Content-Length"]), len(response.get_data()))

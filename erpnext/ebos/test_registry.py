# Copyright (c) 2026, ESAFE and contributors
# License: GNU General Public License v3. See license.txt

from unittest.mock import MagicMock, patch

import frappe

from erpnext.ebos import registry
from erpnext.tests.utils import ERPNextTestSuite


class TestEbosAppRegistry(ERPNextTestSuite):
	def _discover(self, entries, overrides=None, allowed=True):
		def hooks(name, app_name):
			self.assertEqual(app_name, "esafe_reports")
			return entries if name == "add_to_apps_screen" else overrides or []

		with (
			patch.object(frappe, "get_installed_apps", return_value=["frappe", "erpnext", "esafe_reports"]),
			patch.object(frappe, "get_hooks", side_effect=hooks),
			patch.object(frappe, "get_attr", return_value=MagicMock(return_value=allowed)),
			patch.object(frappe, "get_roles", return_value=["Employee"]),
		):
			return registry.get_workspace_apps()

	def test_existing_app_launcher_is_discovered(self):
		apps = self._discover(
			[
				{
					"name": "esafe_reports",
					"title": "ESAFE Reports",
					"route": "/esafe-reports?v=1",
					"has_permission": "esafe_reports.permissions.can_open_app",
				}
			]
		)
		self.assertEqual(len(apps), 1)
		self.assertEqual(apps[0]["route"], "/esafe-reports?v=1")
		self.assertEqual(apps[0]["label"], "ESAFE Reports")

	def test_denied_app_is_not_exposed(self):
		self.assertEqual(
			self._discover([{"route": "/reports", "has_permission": "app.allowed"}], allowed=False), []
		)

	def test_explicit_ebos_entry_replaces_standard_entry(self):
		apps = self._discover(
			[{"name": "esafe_reports", "route": "/old", "has_permission": "app.allowed"}],
			[
				{
					"name": "esafe_reports",
					"title": "My reports",
					"route": "/new",
					"has_permission": "app.allowed",
				}
			],
		)
		self.assertEqual(len(apps), 1)
		self.assertEqual(apps[0]["route"], "/new")

	def test_entries_without_a_policy_are_hidden_from_staff(self):
		self.assertEqual(self._discover([{"route": "/reports"}]), [])

	def test_external_and_unsafe_routes_are_rejected(self):
		for route in (
			"https://example.com",
			"//example.com",
			"/%2fexample.com",
			"/\\example.com",
			"/x%0ay",
			"javascript:alert(1)",
			"/ebos",
		):
			with self.subTest(route=route):
				self.assertIsNone(registry._local_route(route))

	def test_failed_permission_callback_does_not_break_workspace(self):
		with (
			patch.object(frappe, "get_installed_apps", return_value=["esafe_reports"]),
			patch.object(
				frappe, "get_hooks", return_value=[{"route": "/reports", "has_permission": "app.allowed"}]
			),
			patch.object(frappe, "get_attr", side_effect=ImportError("Not available")),
			patch.object(frappe, "log_error") as log,
		):
			self.assertEqual(registry.get_workspace_apps(), [])
			self.assertTrue(log.called)

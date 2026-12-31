# Copyright (c) 2026, ESAFE and contributors
# License: GNU General Public License v3. See license.txt

from unittest.mock import MagicMock, patch

import frappe

from erpnext.ebos import api
from erpnext.setup.doctype.ebos_settings.ebos_settings import EbosSettings
from erpnext.tests.utils import ERPNextTestSuite


class TestEbosWorkspace(ERPNextTestSuite):
	def test_system_users_enter_ebos(self):
		with patch.object(frappe, "get_cached_value", return_value="System User"):
			self.assertEqual(api.get_home_page("staff@example.test"), "ebos")

	def test_website_users_keep_framework_portal_routing(self):
		with patch.object(frappe, "get_cached_value", return_value="Website User"):
			self.assertIsNone(api.get_home_page("customer@example.test"))
			self.assertIsNone(api.get_home_page("Guest"))

	def test_guest_cannot_read_workspace(self):
		with self.set_user("Guest"):
			self.assertRaisesRegex(
				frappe.PermissionError, "Log in with a system user account", api.get_workspace
			)

	def test_website_user_cannot_read_workspace(self):
		with patch.object(frappe, "get_cached_value", return_value="Website User"):
			self.assertRaises(frappe.PermissionError, api.check_access)

	def test_preference_validation_does_not_partially_write(self):
		with (
			patch.object(api, "check_access"),
			patch.object(frappe.defaults, "set_user_default") as save,
		):
			self.assertRaises(frappe.ValidationError, api.save_preferences, mode="flow", theme="invalid")
			save.assert_not_called()

	def test_user_preferences_are_saved_for_current_user(self):
		with (
			patch.object(api, "check_access"),
			patch.object(frappe.defaults, "set_user_default") as save,
		):
			api.save_preferences(mode="role", theme="dark")
			self.assertEqual(save.call_count, 2)
			save.assert_any_call("ebos_mode", "role")
			save.assert_any_call("ebos_theme", "dark")

	def test_unpermitted_company_rejected_before_business_reads(self):
		with (
			patch.object(api, "check_access"),
			patch.object(frappe, "get_list", return_value=[frappe._dict(name="Allowed")]) as reads,
			patch.object(api, "_readable", return_value=True),
		):
			self.assertRaises(frappe.PermissionError, api.get_workspace, company="Other Company")
			self.assertEqual(reads.call_count, 1)
			self.assertEqual(reads.call_args.args[0], "Company")

	def test_setup_requires_write_permission(self):
		doc = MagicMock()
		doc.check_permission.side_effect = frappe.PermissionError
		with patch.object(api, "check_access"), patch.object(frappe, "get_single", return_value=doc):
			self.assertRaises(frappe.PermissionError, api.save_setup, ["Trading"], "Trading")
			doc.save.assert_not_called()

	def test_unreadable_modules_do_not_query_business_records(self):
		with (
			patch.object(api, "check_access"),
			patch.object(api, "_settings", return_value={"default_profile": "Trading"}),
			patch.object(api, "get_workspace_apps", return_value=[]),
			patch.object(api, "_readable", side_effect=lambda doctype: doctype == "Company"),
			patch.object(frappe, "has_permission", return_value=False),
			patch.object(frappe.defaults, "get_user_default", return_value=None),
			patch.object(frappe, "get_list", return_value=[frappe._dict(name="Allowed")]) as reads,
		):
			result = api.get_workspace()
			self.assertEqual(result["modules"], [])
			self.assertEqual(result["tasks"], [])
			self.assertEqual(reads.call_count, 1)

	def test_each_business_query_keeps_company_scope(self):
		def read(doctype, **kwargs):
			if doctype == "Company":
				return [frappe._dict(name="Allowed")]
			self.assertEqual(doctype, "Sales Order")
			self.assertEqual(kwargs["filters"]["company"], "Allowed")
			self.assertNotIn("ignore_permissions", kwargs)
			return [frappe._dict(total=3)] if {"COUNT": "name", "as": "total"} in kwargs["fields"] else []

		meta = MagicMock(is_submittable=True)
		meta.has_field.side_effect = lambda field: field in ("company", "status", "customer")
		with (
			patch.object(api, "check_access"),
			patch.object(api, "_settings", return_value={"default_profile": "Trading"}),
			patch.object(api, "get_workspace_apps", return_value=[]),
			patch.object(api, "_readable", side_effect=lambda doctype: doctype in ("Company", "Sales Order")),
			patch.object(frappe, "has_permission", return_value=True),
			patch.object(frappe, "get_meta", return_value=meta),
			patch.object(frappe.defaults, "get_user_default", return_value=None),
			patch.object(frappe, "get_list", side_effect=read),
		):
			result = api.get_workspace(company="Allowed")
			self.assertEqual(result["modules"][0]["count"], 3)

	def test_starting_profile_must_be_enabled(self):
		doc = frappe.get_doc({"doctype": "Ebos Settings", "enable_trading": 1, "default_profile": "Services"})
		self.assertRaises(frappe.ValidationError, EbosSettings.validate, doc)

	def test_at_least_one_profile_required(self):
		doc = frappe.get_doc({"doctype": "Ebos Settings", "enable_trading": 0, "default_profile": "Trading"})
		self.assertRaises(frappe.ValidationError, EbosSettings.validate, doc)

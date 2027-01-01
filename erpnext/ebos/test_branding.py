# Copyright (c) 2026, ESAFE and contributors
# License: GNU General Public License v3. See license.txt

import unittest
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

from erpnext.ebos import branding


class TestEbosBranding(unittest.TestCase):
	def test_branding_settings_are_applied_and_custom_help_is_preserved(self):
		docs = {dt: MagicMock() for dt in ("System Settings", "Website Settings", "Navbar Settings")}
		for doc in docs.values():
			doc.meta.has_field.return_value = True
			doc.get.return_value = ""
		legacy = SimpleNamespace(is_standard=1, item_label="Documentation", route="https://docs.erpnext.com")
		custom = SimpleNamespace(is_standard=0, item_label="Company handbook", route="/handbook")
		docs["Navbar Settings"].get.side_effect = lambda key: (
			[legacy, custom] if key == "help_dropdown" else []
		)
		with patch.object(branding, "frappe") as framework:
			framework.get_single.side_effect = docs.__getitem__
			branding.apply_branding()
			framework.clear_cache.assert_called_once_with()
		docs["System Settings"].set.assert_any_call("app_name", "ebos")
		docs["Website Settings"].set.assert_any_call("app_logo", branding.LOGO)
		docs["Website Settings"].set.assert_any_call("footer_powered", "Powered by ebos")
		docs["Navbar Settings"].set.assert_any_call("help_dropdown", [custom])
		for doc in docs.values():
			doc.save.assert_called_once_with(ignore_permissions=True)

	def test_unchanged_settings_are_not_saved_again(self):
		docs = {dt: MagicMock() for dt in ("System Settings", "Website Settings", "Navbar Settings")}
		values = {
			"app_name": "ebos",
			"app_logo": branding.LOGO,
			"favicon": branding.ICON,
			"splash_image": branding.LOGO,
			"brand_html": f'<img src="{branding.LOGO}" alt="ebos" width="139" height="49">',
			"footer_powered": "Powered by ebos",
		}
		for dt, doc in docs.items():
			doc.meta.has_field.side_effect = lambda key: key in values
			current = {**values, "app_logo": branding.ICON if dt == "Navbar Settings" else branding.LOGO}
			doc.get.side_effect = lambda key, current=current: current.get(key, [])
		with patch.object(branding, "frappe") as framework:
			framework.get_single.side_effect = docs.__getitem__
			branding.apply_branding()
		for doc in docs.values():
			doc.save.assert_not_called()

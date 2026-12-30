# Copyright (c) 2026, ESAFE and contributors
# License: GNU General Public License v3. See license.txt

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import cint


class EbosSettings(Document):
	def validate(self):
		if not any(cint(self.get(f"enable_{profile}")) for profile in ("trading", "retail", "services")):
			frappe.throw(_("Select at least one business profile."))
		if self.default_profile not in ("Trading", "Retail", "Services") or not cint(
			self.get(f"enable_{self.default_profile.lower()}")
		):
			frappe.throw(_("The starting profile must be enabled."))

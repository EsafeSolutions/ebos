# Copyright (c) 2026, ESAFE and contributors
# License: GNU General Public License v3. See license.txt

"""Run on a disposable v16 test site after migration, never on production."""

import base64

import frappe
from frappe.utils import getdate, today

from erpnext.ebos import accounting
from erpnext.tests.utils import ERPNextTestSuite


class TestEasyAccountingIntegration(ERPNextTestSuite):
	def setUp(self):
		self.load_test_records("Purchase Invoice")
		self.load_test_records("Payment Entry")

	def test_monthly_template_generates_only_a_draft_without_copying_supplier_reference(self):
		with self.set_user("Administrator"):
			company = frappe.get_doc("Company", "_Test Company")
			expense = frappe.get_list(
				"Account",
				filters={"company": company.name, "root_type": "Expense", "is_group": 0, "disabled": 0},
				pluck="name",
				limit_page_length=1,
			)[0]
			result = accounting.create_expense_template(
				company.name,
				"_Test Supplier",
				expense,
				company.default_currency,
				100,
				1,
				"Monthly office expense",
			)
			template = frappe.get_doc("Purchase Invoice", result["name"])
			self.assertEqual(template.docstatus, 0)
			self.assertFalse(template.bill_no)
			self.assertTrue(frappe.get_meta("Purchase Invoice").allow_auto_repeat)
			schedule = accounting.create_monthly_schedule(
				company.name, template.name, today(), month_end=getdate().day > 28
			)
			repeat = frappe.get_doc("Auto Repeat", schedule["name"])
			self.assertFalse(repeat.submit_on_creation)
			repeat.next_schedule_date = today()
			generated = repeat.make_new_document()
			self.assertEqual(generated.docstatus, 0)
			self.assertFalse(generated.bill_no)
			self.assertEqual(generated.items[0].expense_account, expense)
			self.assertFalse(
				frappe.db.exists(
					"GL Entry", {"voucher_type": "Purchase Invoice", "voucher_no": generated.name}
				)
			)
			accounting.toggle_schedule(company.name, repeat.name, 1)
			repeat.reload()
			self.assertTrue(repeat.disabled)

	def test_transfer_receipt_is_stored_privately_on_the_bill(self):
		from erpnext.accounts.doctype.purchase_invoice.test_purchase_invoice import make_purchase_invoice

		with self.set_user("Administrator"):
			bill = make_purchase_invoice(do_not_submit=True)
			result = accounting.attach_receipt(
				bill.company,
				"Purchase Invoice",
				bill.name,
				"ebos-receipt-test.pdf",
				base64.b64encode(b"%PDF-1.7\n%%EOF").decode(),
			)
			file = frappe.get_doc("File", result["name"])
			self.assertTrue(file.is_private)
			self.assertEqual(file.attached_to_name, bill.name)
			self.assertEqual(file.attached_to_doctype, "Purchase Invoice")
			self.assertIn(
				file.name,
				[f.name for f in accounting.get_receipts(bill.company, "Purchase Invoice", bill.name)],
			)

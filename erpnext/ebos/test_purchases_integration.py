# Copyright (c) 2026, ESAFE and contributors
# License: GNU General Public License v3. See license.txt

"""Run only on a disposable v16 test site with standard test records."""

import frappe
from frappe.utils import today

from erpnext.buying.doctype.purchase_order.test_purchase_order import create_purchase_order
from erpnext.ebos.purchases import get_purchase_journey, prepare_purchase_step
from erpnext.tests.utils import ERPNextTestSuite


class TestPurchaseJourneyIntegration(ERPNextTestSuite):
	def setUp(self):
		for doctype in ("Purchase Order", "Purchase Receipt", "Purchase Invoice", "Payment Entry"):
			self.load_test_records(doctype)

	def test_partial_receipt_supplier_bill_and_payment(self):
		with self.set_user("Administrator"):
			company = frappe.get_doc("Company", "_Test Company")
			company.default_bank_account = "_Test Bank - _TC"
			company.save()
			order = create_purchase_order(qty=10, rate=100)
			result = prepare_purchase_step(order.name, "receive", order.name)
			receipt = frappe.get_doc(result["doctype"], result["name"])
			self.assertEqual(receipt.docstatus, 0)
			with self.assertRaises(frappe.ValidationError):
				prepare_purchase_step(order.name, "receive", order.name)
			receipt.items[0].qty = 4
			receipt.save().submit()
			self.assertAlmostEqual(get_purchase_journey(order.name)["order"]["per_received"], 40)
			result = prepare_purchase_step(
				order.name, "bill_receipt", receipt.name, bill_no="EBOS-SUPPLIER-TEST-1", bill_date=today()
			)
			bill = frappe.get_doc(result["doctype"], result["name"])
			self.assertEqual(bill.bill_no, "EBOS-SUPPLIER-TEST-1")
			bill.submit()
			self.assertEqual(bill.items[0].qty, 4)
			self.assertAlmostEqual(get_purchase_journey(order.name)["order"]["per_billed"], 40)
			balance = bill.outstanding_amount
			result = prepare_purchase_step(
				order.name,
				"payment",
				bill.name,
				amount=balance / 2,
				reference_no="EBOS-SUPPLIER-PARTIAL",
				reference_date=today(),
			)
			payment = frappe.get_doc(result["doctype"], result["name"])
			self.assertEqual(payment.payment_type, "Pay")
			self.assertEqual(payment.docstatus, 0)
			bill.reload()
			self.assertEqual(bill.outstanding_amount, balance)
			payment.submit()
			bill.reload()
			self.assertAlmostEqual(bill.outstanding_amount, balance / 2)
			result = prepare_purchase_step(
				order.name,
				"payment",
				bill.name,
				amount=bill.outstanding_amount,
				reference_no="EBOS-SUPPLIER-FINAL",
				reference_date=today(),
			)
			frappe.get_doc(result["doctype"], result["name"]).submit()
			journey = get_purchase_journey(order.name)
			self.assertEqual(journey["invoices"][0].outstanding_amount, 0)
			self.assertEqual(len(journey["payments"]), 2)
			self.assertFalse(any(action["kind"] == "payment" for action in journey["actions"]))
			self.assertTrue(
				any(action["kind"] == "receive" and action["enabled"] for action in journey["actions"])
			)

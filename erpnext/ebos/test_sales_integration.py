# Copyright (c) 2026, ESAFE and contributors
# License: GNU General Public License v3. See license.txt

"""Run on a disposable v16 test site with ERPNext test records, never production."""

import frappe
from frappe.utils import today

from erpnext.ebos.sales import get_sales_journey, prepare_sales_step
from erpnext.selling.doctype.sales_order.test_sales_order import make_sales_order
from erpnext.stock.doctype.stock_entry.stock_entry_utils import make_stock_entry
from erpnext.tests.utils import ERPNextTestSuite


class TestSalesJourneyIntegration(ERPNextTestSuite):
	def setUp(self):
		for doctype in ("Sales Order", "Stock Entry", "Payment Entry"):
			self.load_test_records(doctype)

	def test_partial_delivery_invoice_and_payments(self):
		with self.set_user("Administrator"):
			company = frappe.get_doc("Company", "_Test Company")
			company.default_bank_account = "_Test Bank - _TC"
			company.save()
			make_stock_entry(item_code="_Test Item", qty=10, to_warehouse="_Test Warehouse - _TC", rate=100)
			order = make_sales_order(qty=10, rate=100)
			result = prepare_sales_step(order.name, "delivery", order.name)
			delivery = frappe.get_doc(result["doctype"], result["name"])
			self.assertEqual(delivery.docstatus, 0)
			with self.assertRaises(frappe.ValidationError):
				prepare_sales_step(order.name, "delivery", order.name)
			delivery.items[0].qty = 4
			delivery.save().submit()
			self.assertAlmostEqual(get_sales_journey(order.name)["order"]["per_delivered"], 40)
			result = prepare_sales_step(order.name, "invoice_delivery", delivery.name)
			invoice = frappe.get_doc(result["doctype"], result["name"])
			invoice.submit()
			self.assertEqual(invoice.items[0].qty, 4)
			self.assertAlmostEqual(get_sales_journey(order.name)["order"]["per_billed"], 40)
			balance = invoice.outstanding_amount
			result = prepare_sales_step(
				order.name,
				"payment",
				invoice.name,
				amount=balance / 2,
				reference_no="EBOS-TEST-PARTIAL",
				reference_date=today(),
			)
			payment = frappe.get_doc(result["doctype"], result["name"])
			self.assertEqual(payment.docstatus, 0)
			invoice.reload()
			self.assertEqual(invoice.outstanding_amount, balance)
			payment.submit()
			invoice.reload()
			self.assertAlmostEqual(invoice.outstanding_amount, balance / 2)
			result = prepare_sales_step(
				order.name,
				"payment",
				invoice.name,
				amount=invoice.outstanding_amount,
				reference_no="EBOS-TEST-FINAL",
				reference_date=today(),
			)
			frappe.get_doc(result["doctype"], result["name"]).submit()
			journey = get_sales_journey(order.name)
			self.assertEqual(journey["invoices"][0].outstanding_amount, 0)
			self.assertEqual(len(journey["payments"]), 2)
			self.assertFalse(any(action["kind"] == "payment" for action in journey["actions"]))
			# The unfulfilled six units still have a next delivery action.
			self.assertTrue(
				any(action["kind"] == "delivery" and action["enabled"] for action in journey["actions"])
			)

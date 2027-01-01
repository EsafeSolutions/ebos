# Copyright (c) 2026, ESAFE and contributors
# License: GNU General Public License v3. See license.txt

import sys
import unittest
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

from erpnext.ebos import sales


class Row(dict):
	def __getattr__(self, key):
		return self.get(key)


class TestSalesJourney(unittest.TestCase):
	"""Service behavior tests; separate site tests exercise real mappers and ledgers."""

	def setUp(self):
		self.frappe = MagicMock()
		self.frappe.has_permission.return_value = True
		self.frappe.db.exists.return_value = None
		self.frappe.db.get_value.return_value = None
		self.frappe.throw.side_effect = ValueError
		self.patch = patch.object(sales, "frappe", self.frappe)
		self.patch.start()
		self.addCleanup(self.patch.stop)
		self.order = Row(
			name="SO-1",
			docstatus=1,
			status="To Deliver and Bill",
			per_delivered=40,
			per_billed=20,
			skip_delivery_note=0,
			company="Company A",
			currency="USD",
			grand_total=100,
		)
		self.delivery = Row(name="DN-1", docstatus=1, status="To Bill", is_return=0, per_billed=0)
		self.invoice = Row(
			name="SI-1",
			docstatus=1,
			status="Unpaid",
			is_return=0,
			outstanding_amount=50,
			currency="USD",
			party_account_currency="LKR",
		)

	def journey(self, deliveries=None, invoices=None):
		with (
			patch.object(sales, "_order", return_value=self.order),
			patch.object(sales, "_documents", return_value=(deliveries or [], invoices or [], [])),
		):
			return sales.get_sales_journey("SO-1")

	def test_partial_goods_journey_offers_remaining_delivery_invoice_and_payment(self):
		data = self.journey([self.delivery], [self.invoice])
		self.assertEqual([a["kind"] for a in data["actions"]], ["delivery", "invoice_delivery", "payment"])
		self.assertEqual(data["order"]["per_delivered"], 40)
		self.assertEqual(data["invoices"][0].party_account_currency, "LKR")

	def test_existing_draft_blocks_new_action_without_disclosing_identifier(self):
		self.frappe.db.exists.return_value = "PRIVATE-DRAFT"
		actions = self.journey([self.delivery], [self.invoice])["actions"]
		self.assertTrue(all(not a["enabled"] for a in actions))
		self.assertNotIn("PRIVATE-DRAFT", str(actions))

	def test_services_skip_delivery_and_invoice_directly(self):
		self.order.skip_delivery_note = 1
		self.assertEqual([a["kind"] for a in self.journey()["actions"]], ["invoice_order"])

	def test_cancelled_and_draft_orders_have_no_next_actions(self):
		for status in (0, 2):
			self.order.docstatus = status
			self.assertEqual(self.journey([self.delivery], [self.invoice])["actions"], [])

	def test_closed_and_held_orders_can_collect_existing_invoices_only(self):
		for status in ("Closed", "On Hold"):
			self.order.status = status
			self.assertEqual(
				[a["kind"] for a in self.journey([self.delivery], [self.invoice])["actions"]], ["payment"]
			)

	def test_cancelled_draft_return_and_fully_billed_deliveries_are_not_invoiced(self):
		for changes in (
			{"docstatus": 0},
			{"docstatus": 2},
			{"is_return": 1},
			{"per_billed": 100},
			{"status": "Closed"},
		):
			row = Row(self.delivery)
			row.update(changes)
			self.assertNotIn("invoice_delivery", [a["kind"] for a in self.journey([row])["actions"]])

	def test_paid_cancelled_draft_and_credit_invoices_offer_no_payment(self):
		for changes in (
			{"outstanding_amount": 0},
			{"outstanding_amount": -5},
			{"docstatus": 0},
			{"docstatus": 2},
			{"is_return": 1},
		):
			row = Row(self.invoice)
			row.update(changes)
			self.assertNotIn("payment", [a["kind"] for a in self.journey(invoices=[row])["actions"]])

	def test_create_permission_denied_disables_actions(self):
		self.frappe.has_permission.side_effect = lambda dt, p: p != "create"
		self.assertTrue(
			all(not a["enabled"] for a in self.journey([self.delivery], [self.invoice])["actions"])
		)

	def test_unreadable_documents_are_not_queried(self):
		self.frappe.has_permission.return_value = False
		self.assertEqual(sales._documents(self.order), ([], [], []))
		self.frappe.get_list.assert_not_called()

	def test_link_queries_use_parent_permissions_and_typed_payment_references(self):
		self.frappe.get_list.side_effect = [[self.delivery], [self.invoice], []]
		sales._documents(self.order)
		calls = self.frappe.get_list.call_args_list
		self.assertEqual([c.args[0] for c in calls], ["Delivery Note", "Sales Invoice", "Payment Entry"])
		self.assertIn(
			["Payment Entry Reference", "reference_doctype", "=", "Sales Invoice"], calls[2].kwargs["filters"]
		)

	def test_order_access_checked_before_reading(self):
		api = SimpleNamespace(check_access=MagicMock(side_effect=PermissionError))
		with patch.dict(sys.modules, {"erpnext.ebos.api": api}):
			self.assertRaises(PermissionError, sales._order, "SO-1")
		self.frappe.get_doc.assert_not_called()

	def test_document_read_permission_and_lock_are_required(self):
		api = SimpleNamespace(check_access=MagicMock())
		with patch.dict(sys.modules, {"erpnext.ebos.api": api}):
			sales._order("SO-1", lock=True)
		self.frappe.get_doc.assert_called_once_with("Sales Order", "SO-1", for_update=True)
		self.frappe.get_doc.return_value.check_permission.assert_called_once_with("read")

	def test_stale_or_forged_action_does_not_create_document(self):
		with (
			patch.object(sales, "_order", return_value=self.order),
			patch.object(sales, "_journey", return_value={"actions": []}),
		):
			self.assertRaises(ValueError, sales.prepare_sales_step, "SO-1", "payment", "OTHER-INVOICE")
		self.frappe.get_doc.assert_not_called()

	def test_prepare_delivery_inserts_draft_using_standard_mapper_without_submit(self):
		doc = MagicMock(doctype="Delivery Note")
		doc.name = "DRAFT-DN"
		mapper = SimpleNamespace(
			make_delivery_note=MagicMock(return_value=doc), make_sales_invoice=MagicMock()
		)
		with (
			patch.object(sales, "_order", return_value=self.order) as read,
			patch.object(
				sales,
				"_journey",
				return_value={"actions": [{"kind": "delivery", "source": "SO-1", "enabled": True}]},
			),
			patch.dict(sys.modules, {"erpnext.selling.doctype.sales_order.sales_order": mapper}),
		):
			result = sales.prepare_sales_step("SO-1", "delivery", "SO-1")
		read.assert_called_once_with("SO-1", lock=True)
		mapper.make_delivery_note.assert_called_once_with("SO-1")
		doc.check_permission.assert_called_once_with("create")
		doc.insert.assert_called_once_with()
		doc.submit.assert_not_called()
		self.assertEqual(result, {"doctype": "Delivery Note", "name": "DRAFT-DN"})

	def test_payment_rechecks_settlement_under_invoice_lock(self):
		invoice = MagicMock(docstatus=1, is_return=0, outstanding_amount=0)
		self.frappe.get_doc.return_value = invoice
		mapper = SimpleNamespace(
			get_bank_cash_account=MagicMock(return_value=True), get_payment_entry=MagicMock()
		)
		with (
			patch.object(sales, "_order", return_value=self.order),
			patch.object(
				sales,
				"_journey",
				return_value={"actions": [{"kind": "payment", "source": "SI-1", "enabled": True}]},
			),
			patch.dict(sys.modules, {"erpnext.accounts.doctype.payment_entry.payment_entry": mapper}),
		):
			self.assertRaises(ValueError, sales.prepare_sales_step, "SO-1", "payment", "SI-1")
		self.frappe.get_doc.assert_called_once_with("Sales Invoice", "SI-1", for_update=True)
		mapper.get_payment_entry.assert_not_called()

	def test_partial_payment_uses_real_reference_and_standard_mapper(self):
		invoice = MagicMock(docstatus=1, is_return=0, outstanding_amount=100)
		self.frappe.get_doc.return_value = invoice
		doc = MagicMock(doctype="Payment Entry")
		doc.name = "DRAFT-PE"
		mapper = SimpleNamespace(
			get_bank_cash_account=MagicMock(return_value=True), get_payment_entry=MagicMock(return_value=doc)
		)
		with (
			patch.object(sales, "_order", return_value=self.order),
			patch.object(
				sales,
				"_journey",
				return_value={"actions": [{"kind": "payment", "source": "SI-1", "enabled": True}]},
			),
			patch.dict(sys.modules, {"erpnext.accounts.doctype.payment_entry.payment_entry": mapper}),
		):
			sales.prepare_sales_step(
				"SO-1", "payment", "SI-1", amount=40, reference_no="BANK-REF-1", reference_date="2026-12-30"
			)
		self.assertEqual(mapper.get_payment_entry.call_args.kwargs["party_amount"], 40)
		self.assertEqual(doc.reference_no, "BANK-REF-1")
		doc.insert.assert_called_once_with()
		doc.submit.assert_not_called()

	def test_invalid_payment_amounts_and_missing_reference_do_not_map(self):
		self.frappe.get_doc.return_value = MagicMock(docstatus=1, is_return=0, outstanding_amount=100)
		mapper = SimpleNamespace(
			get_bank_cash_account=MagicMock(return_value=True), get_payment_entry=MagicMock()
		)
		with (
			patch.object(sales, "_order", return_value=self.order),
			patch.object(
				sales,
				"_journey",
				return_value={"actions": [{"kind": "payment", "source": "SI-1", "enabled": True}]},
			),
			patch.dict(sys.modules, {"erpnext.accounts.doctype.payment_entry.payment_entry": mapper}),
		):
			for amount in (-1, 0, 101, float("nan"), float("inf")):
				self.assertRaises(
					ValueError,
					sales.prepare_sales_step,
					"SO-1",
					"payment",
					"SI-1",
					amount=amount,
					reference_no="REF",
					reference_date="2026-12-30",
				)
			self.assertRaises(ValueError, sales.prepare_sales_step, "SO-1", "payment", "SI-1", amount=40)
		mapper.get_payment_entry.assert_not_called()

	def test_order_search_is_paginated_and_company_scoped(self):
		api = SimpleNamespace(check_access=MagicMock())
		self.frappe.get_list.return_value = [Row(name=f"SO-{i}") for i in range(21)]
		with patch.dict(sys.modules, {"erpnext.ebos.api": api}):
			data = sales.list_sales_orders("Customer", company="Company A", start=20)
		self.assertEqual(len(data["orders"]), 20)
		self.assertTrue(data["has_more"])
		self.assertEqual(self.frappe.get_list.call_args.kwargs["filters"], {"company": "Company A"})
		self.assertEqual(self.frappe.get_list.call_args.kwargs["limit_start"], 20)

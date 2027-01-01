# Copyright (c) 2026, ESAFE and contributors
# License: GNU General Public License v3. See license.txt

import sys
import unittest
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

from erpnext.ebos import purchases
from erpnext.ebos import sales as shared_sales


class Row(dict):
	def __getattr__(self, key):
		return self.get(key)


class TestPurchaseJourney(unittest.TestCase):
	"""Service behavior tests; separate site tests exercise real mappers and ledgers."""

	def setUp(self):
		self.frappe = MagicMock()
		self.frappe.has_permission.return_value = True
		self.frappe.db.exists.return_value = None
		self.frappe.db.get_value.return_value = None
		self.frappe.throw.side_effect = ValueError
		self.patch = patch.object(purchases, "frappe", self.frappe)
		self.patch.start()
		self.shared_patch = patch.object(shared_sales, "frappe", self.frappe)
		self.shared_patch.start()
		self.addCleanup(self.shared_patch.stop)
		self.frappe.get_cached_value.return_value = 1
		self.addCleanup(self.patch.stop)
		self.order = Row(
			name="PO-1",
			docstatus=1,
			status="To Receive and Bill",
			per_received=40,
			per_billed=20,
			company="Company A",
			currency="USD",
			grand_total=100,
		)
		self.order.items = [Row(item_code="ITEM-1", is_fixed_asset=0)]
		self.receipt = Row(name="PR-1", docstatus=1, status="To Bill", is_return=0, per_billed=0)
		self.invoice = Row(
			name="PI-1",
			docstatus=1,
			status="Unpaid",
			is_return=0,
			outstanding_amount=50,
			currency="USD",
			party_account_currency="LKR",
		)

	def journey(self, receipts=None, invoices=None):
		with (
			patch.object(purchases, "_order", return_value=self.order),
			patch.object(purchases, "_documents", return_value=(receipts or [], invoices or [], [])),
		):
			return purchases.get_purchase_journey("PO-1")

	def test_partial_goods_journey_offers_remaining_receipt_invoice_and_payment(self):
		data = self.journey([self.receipt], [self.invoice])
		self.assertEqual([a["kind"] for a in data["actions"]], ["receive", "bill_receipt", "payment"])
		self.assertEqual(data["order"]["per_received"], 40)
		self.assertEqual(data["invoices"][0].party_account_currency, "LKR")

	def test_existing_draft_blocks_new_action_without_disclosing_identifier(self):
		self.frappe.db.exists.return_value = "PRIVATE-DRAFT"
		actions = self.journey([self.receipt], [self.invoice])["actions"]
		self.assertTrue(all(not a["enabled"] for a in actions))
		self.assertNotIn("PRIVATE-DRAFT", str(actions))

	def test_services_skip_receipt_and_invoice_directly(self):
		self.frappe.get_cached_value.return_value = 0
		self.assertEqual([a["kind"] for a in self.journey()["actions"]], ["bill_order"])

	def test_cancelled_and_draft_orders_have_no_next_actions(self):
		for status in (0, 2):
			self.order.docstatus = status
			self.assertEqual(self.journey([self.receipt], [self.invoice])["actions"], [])

	def test_closed_and_held_orders_can_collect_existing_invoices_only(self):
		for status in ("Closed", "On Hold"):
			self.order.status = status
			self.assertEqual(
				[a["kind"] for a in self.journey([self.receipt], [self.invoice])["actions"]], ["payment"]
			)

	def test_cancelled_draft_return_and_fully_billed_receipts_are_not_invoiced(self):
		for changes in (
			{"docstatus": 0},
			{"docstatus": 2},
			{"is_return": 1},
			{"per_billed": 100},
			{"status": "Closed"},
		):
			row = Row(self.receipt)
			row.update(changes)
			self.assertNotIn("bill_receipt", [a["kind"] for a in self.journey([row])["actions"]])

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
			all(not a["enabled"] for a in self.journey([self.receipt], [self.invoice])["actions"])
		)

	def test_unreadable_documents_are_not_queried(self):
		self.frappe.has_permission.return_value = False
		self.assertEqual(purchases._documents(self.order), ([], [], []))
		self.frappe.get_list.assert_not_called()

	def test_link_queries_use_parent_permissions_and_typed_payment_references(self):
		self.frappe.get_list.side_effect = [[self.receipt], [self.invoice], []]
		purchases._documents(self.order)
		calls = self.frappe.get_list.call_args_list
		self.assertEqual(
			[c.args[0] for c in calls], ["Purchase Receipt", "Purchase Invoice", "Payment Entry"]
		)
		self.assertIn(
			["Payment Entry Reference", "reference_doctype", "=", "Purchase Invoice"],
			calls[2].kwargs["filters"],
		)

	def test_order_access_checked_before_reading(self):
		api = SimpleNamespace(check_access=MagicMock(side_effect=PermissionError))
		with patch.dict(sys.modules, {"erpnext.ebos.api": api}):
			self.assertRaises(PermissionError, purchases._order, "PO-1")
		self.frappe.get_doc.assert_not_called()

	def test_document_read_permission_and_lock_are_required(self):
		api = SimpleNamespace(check_access=MagicMock())
		with patch.dict(sys.modules, {"erpnext.ebos.api": api}):
			purchases._order("PO-1", lock=True)
		self.frappe.get_doc.assert_called_once_with("Purchase Order", "PO-1", for_update=True)
		self.frappe.get_doc.return_value.check_permission.assert_called_once_with("read")

	def test_stale_or_forged_action_does_not_create_document(self):
		with (
			patch.object(purchases, "_order", return_value=self.order),
			patch.object(purchases, "_journey", return_value={"actions": []}),
		):
			self.assertRaises(ValueError, purchases.prepare_purchase_step, "PO-1", "payment", "OTHER-INVOICE")
		self.frappe.get_doc.assert_not_called()

	def test_prepare_receipt_inserts_draft_using_standard_mapper_without_submit(self):
		doc = MagicMock(doctype="Purchase Receipt")
		doc.name = "DRAFT-DN"
		mapper = SimpleNamespace(
			make_purchase_receipt=MagicMock(return_value=doc), make_purchase_invoice=MagicMock()
		)
		with (
			patch.object(purchases, "_order", return_value=self.order) as read,
			patch.object(
				purchases,
				"_journey",
				return_value={"actions": [{"kind": "receive", "source": "PO-1", "enabled": True}]},
			),
			patch.dict(sys.modules, {"erpnext.buying.doctype.purchase_order.purchase_order": mapper}),
		):
			result = purchases.prepare_purchase_step("PO-1", "receive", "PO-1")
		read.assert_called_once_with("PO-1", lock=True)
		mapper.make_purchase_receipt.assert_called_once_with("PO-1")
		doc.check_permission.assert_called_once_with("create")
		doc.insert.assert_called_once_with()
		doc.submit.assert_not_called()
		self.assertEqual(result, {"doctype": "Purchase Receipt", "name": "DRAFT-DN"})

	def test_payment_rechecks_settlement_under_invoice_lock(self):
		invoice = MagicMock(docstatus=1, is_return=0, outstanding_amount=0)
		invoice.invoice_is_blocked.return_value = False
		self.frappe.get_doc.return_value = invoice
		mapper = SimpleNamespace(
			get_bank_cash_account=MagicMock(return_value=True), get_payment_entry=MagicMock()
		)
		with (
			patch.object(purchases, "_order", return_value=self.order),
			patch.object(
				purchases,
				"_journey",
				return_value={"actions": [{"kind": "payment", "source": "PI-1", "enabled": True}]},
			),
			patch.dict(sys.modules, {"erpnext.accounts.doctype.payment_entry.payment_entry": mapper}),
		):
			self.assertRaises(ValueError, purchases.prepare_purchase_step, "PO-1", "payment", "PI-1")
		self.frappe.get_doc.assert_called_once_with("Purchase Invoice", "PI-1", for_update=True)
		mapper.get_payment_entry.assert_not_called()

	def test_partial_payment_uses_real_reference_and_standard_mapper(self):
		invoice = MagicMock(docstatus=1, is_return=0, outstanding_amount=100)
		invoice.invoice_is_blocked.return_value = False
		self.frappe.get_doc.return_value = invoice
		doc = MagicMock(doctype="Payment Entry")
		doc.name = "DRAFT-PE"
		mapper = SimpleNamespace(
			get_bank_cash_account=MagicMock(return_value=True), get_payment_entry=MagicMock(return_value=doc)
		)
		with (
			patch.object(purchases, "_order", return_value=self.order),
			patch.object(
				purchases,
				"_journey",
				return_value={"actions": [{"kind": "payment", "source": "PI-1", "enabled": True}]},
			),
			patch.dict(sys.modules, {"erpnext.accounts.doctype.payment_entry.payment_entry": mapper}),
		):
			purchases.prepare_purchase_step(
				"PO-1", "payment", "PI-1", amount=40, reference_no="BANK-REF-1", reference_date="2026-12-30"
			)
		self.assertEqual(mapper.get_payment_entry.call_args.kwargs["party_amount"], 40)
		self.assertEqual(doc.reference_no, "BANK-REF-1")
		doc.insert.assert_called_once_with()
		doc.submit.assert_not_called()

	def test_invalid_payment_amounts_and_missing_reference_do_not_map(self):
		self.frappe.get_doc.return_value = MagicMock(docstatus=1, is_return=0, outstanding_amount=100)
		self.frappe.get_doc.return_value.invoice_is_blocked.return_value = False
		mapper = SimpleNamespace(
			get_bank_cash_account=MagicMock(return_value=True), get_payment_entry=MagicMock()
		)
		with (
			patch.object(purchases, "_order", return_value=self.order),
			patch.object(
				purchases,
				"_journey",
				return_value={"actions": [{"kind": "payment", "source": "PI-1", "enabled": True}]},
			),
			patch.dict(sys.modules, {"erpnext.accounts.doctype.payment_entry.payment_entry": mapper}),
		):
			for amount in (-1, 0, 101, float("nan"), float("inf")):
				self.assertRaises(
					ValueError,
					purchases.prepare_purchase_step,
					"PO-1",
					"payment",
					"PI-1",
					amount=amount,
					reference_no="REF",
					reference_date="2026-12-30",
				)
			self.assertRaises(
				ValueError, purchases.prepare_purchase_step, "PO-1", "payment", "PI-1", amount=40
			)
		mapper.get_payment_entry.assert_not_called()

	def test_order_search_is_paginated_and_company_scoped(self):
		api = SimpleNamespace(check_access=MagicMock())
		self.frappe.get_list.return_value = [Row(name=f"PO-{i}") for i in range(21)]
		with patch.dict(sys.modules, {"erpnext.ebos.api": api}):
			data = purchases.list_purchase_orders("Customer", company="Company A", start=20)
		self.assertEqual(len(data["orders"]), 20)
		self.assertTrue(data["has_more"])
		self.assertEqual(self.frappe.get_list.call_args.kwargs["filters"], {"company": "Company A"})
		self.assertEqual(self.frappe.get_list.call_args.kwargs["limit_start"], 20)

	def test_supplier_hold_blocks_payment_until_release(self):
		self.invoice.on_hold = 1
		self.invoice.release_date = "2999-01-01"
		action = next(a for a in self.journey(invoices=[self.invoice])["actions"] if a["kind"] == "payment")
		self.assertFalse(action["enabled"])
		self.assertIn("on hold", action["reason"])
		self.invoice.release_date = "1900-01-01"
		action = next(a for a in self.journey(invoices=[self.invoice])["actions"] if a["kind"] == "payment")
		self.assertTrue(action["enabled"])

	def test_subcontracting_and_supplier_direct_orders_use_advanced_receiving(self):
		self.order.is_subcontracted = 1
		self.assertEqual(self.journey()["actions"], [])
		self.order.is_subcontracted = 0
		self.order.items[0].delivered_by_supplier = 1
		self.assertEqual(self.journey()["actions"], [])

	def test_bill_preparation_requires_and_preserves_supplier_bill_reference(self):
		doc = MagicMock(doctype="Purchase Invoice")
		doc.name = "DRAFT-PI"
		mapper = SimpleNamespace(
			make_purchase_invoice=MagicMock(return_value=doc), make_purchase_receipt=MagicMock()
		)
		with (
			patch.object(purchases, "_order", return_value=self.order),
			patch.object(
				purchases,
				"_journey",
				return_value={"actions": [{"kind": "bill_order", "source": "PO-1", "enabled": True}]},
			),
			patch.dict(sys.modules, {"erpnext.buying.doctype.purchase_order.purchase_order": mapper}),
		):
			self.assertRaises(ValueError, purchases.prepare_purchase_step, "PO-1", "bill_order", "PO-1")
			doc.insert.assert_not_called()
			purchases.prepare_purchase_step(
				"PO-1", "bill_order", "PO-1", bill_no="SUPPLIER-42", bill_date="2026-12-30"
			)
		self.assertEqual(doc.bill_no, "SUPPLIER-42")
		doc.insert.assert_called_once_with()
		doc.submit.assert_not_called()

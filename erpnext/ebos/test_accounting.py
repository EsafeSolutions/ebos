# Copyright (c) 2026, ESAFE and contributors
# License: GNU General Public License v3. See license.txt

import base64
import sys
import unittest
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

from erpnext.ebos import accounting


class Row(dict):
	def __getattr__(self, key):
		return self.get(key)


class TestEasyAccounting(unittest.TestCase):
	def setUp(self):
		self.frappe = MagicMock()
		self.frappe.throw.side_effect = ValueError
		self.frappe.has_permission.return_value = True
		self.frappe.db.exists.return_value = None
		self.frappe.db.get_value.return_value = None
		self.enterContext(patch.object(accounting, "frappe", self.frappe))
		self.enterContext(patch.object(accounting, "check_access"))
		self.company = MagicMock(default_currency="LKR", country="Sri Lanka", default_finance_book=None)
		self.company.name = "Company A"

	def test_company_permission_applies_before_accounting_queries(self):
		self.frappe.get_doc.return_value.check_permission.side_effect = PermissionError
		self.assertRaises(PermissionError, accounting.get_table, "Company A")
		self.frappe.get_list.assert_not_called()

	def test_cashflow_keeps_currencies_and_opening_adjustments_separate(self):
		accounts = [
			Row(name="Bank A", account_currency="LKR", root_type="Asset"),
			Row(name="Bank B", account_currency="USD"),
		]
		opening = [Row(account="Bank A", inflow=100, outflow=20)]
		movements = [
			Row(account="Bank A", posting_date="2027-01-01", is_opening="No", inflow=50, outflow=10),
			Row(account="Bank A", posting_date="2027-01-02", is_opening="Yes", inflow=5, outflow=0),
			Row(account="Bank B", posting_date="2027-01-02", is_opening="No", inflow=12, outflow=2),
		]
		result = accounting._flow_rows(accounts, opening, movements, "LKR", 0)
		self.assertEqual(
			result["summary"],
			[
				{
					"currency": "LKR",
					"opening": 80,
					"inflow": 50,
					"outflow": 10,
					"adjustment": 5,
					"closing": 125,
				},
				{"currency": "USD", "opening": 0, "inflow": 12, "outflow": 2, "adjustment": 0, "closing": 10},
			],
		)
		self.assertEqual(result["rows"][1]["adjustment"], 5)
		same_day = [
			Row(account="Bank A", posting_date="2027-01-01", is_opening="No", inflow=2, outflow=0),
			Row(account="Bank A", posting_date="2027-01-01", is_opening="Yes", inflow=5, outflow=0),
		]
		ordered = accounting._flow_rows(accounts, opening, same_day, "LKR", 0)["rows"]
		self.assertEqual(ordered[0]["adjustment"], 5)
		self.assertEqual(ordered[1]["opening"], 85)

	def test_internal_transfers_have_zero_net_across_same_currency_accounts(self):
		accounts = [Row(name="Bank", account_currency="USD"), Row(name="Cash", account_currency="USD")]
		rows = [
			Row(account="Bank", posting_date="2027-01-01", is_opening="No", inflow=0, outflow=100),
			Row(account="Cash", posting_date="2027-01-01", is_opening="No", inflow=100, outflow=0),
		]
		summary = accounting._flow_rows(accounts, [], rows, "USD", 0)["summary"][0]
		self.assertEqual(summary["closing"], 0)
		self.assertEqual(summary["inflow"], summary["outflow"])

	def test_cashflow_uses_posted_uncancelled_permitted_ledgers_and_finance_book(self):
		self.company.default_finance_book = "Main book"
		self.frappe.get_list.return_value = []
		with patch.object(
			accounting,
			"_accounts",
			return_value=[Row(name="Bank A", account_currency="LKR", root_type="Asset")],
		) as accounts:
			accounting._cashflow(self.company, "2027-01-01", "2027-01-31")
		accounts.assert_called_once_with("Company A", include_disabled=True)
		for call in self.frappe.get_list.call_args_list:
			self.assertEqual(call.args[0], "GL Entry")
			self.assertEqual(call.kwargs["filters"]["is_cancelled"], 0)
			self.assertEqual(call.kwargs["filters"]["account"], ["in", ["Bank A"]])
			self.assertIn(["finance_book", "=", "Main book"], call.kwargs["or_filters"])

	def test_oversized_and_reversed_date_ranges_are_rejected(self):
		for dates in (("2027-02-01", "2027-01-01"), ("2025-01-01", "2027-01-01")):
			self.assertRaises(ValueError, accounting._dates, *dates)

	def test_sort_input_cannot_inject_query_fields(self):
		self.frappe.get_list.return_value = []
		with patch.object(accounting, "_company", return_value=self.company):
			accounting.get_table(
				"Company A",
				start_date="2027-01-01",
				end_date="2027-01-31",
				sort="name; DROP TABLE",
				direction="bad",
			)
		self.assertEqual(self.frappe.get_list.call_args.kwargs["order_by"], "posting_date desc, name desc")

	def test_pagination_returns_only_one_page(self):
		self.frappe.get_list.return_value = [Row(name=str(i)) for i in range(41)]
		with patch.object(accounting, "_company", return_value=self.company):
			data = accounting.get_table(
				"Company A", view="payments", start_date="2027-01-01", end_date="2027-01-31", start=40
			)
		self.assertEqual(len(data["rows"]), 40)
		self.assertTrue(data["has_more"])
		self.assertEqual(self.frappe.get_list.call_args.kwargs["limit_start"], 40)

	def test_bank_numbers_are_masked_and_balances_are_not_invented_without_gl_access(self):
		self.frappe.has_permission.side_effect = lambda dt, ptype, **kw: dt != "GL Entry"
		self.frappe.get_list.return_value = [
			Row(name="Bank 1", account="Bank A", bank_account_no="123456789")
		]
		with patch.object(accounting, "_accounts", return_value=[Row(name="Bank A", account_currency="USD")]):
			row = accounting._banks(self.company)["rows"][0]
		self.assertNotIn("bank_account_no", row)
		self.assertTrue(row["number_mask"].endswith("6789"))
		self.assertIsNone(row["balance"])

	def test_payment_requires_same_company_and_never_maps_wrong_source(self):
		invoice = MagicMock(company="Company B", docstatus=1, is_return=0, outstanding_amount=100)
		mapper = SimpleNamespace(get_payment_entry=MagicMock())
		with (
			patch.object(accounting, "_company", return_value=self.company),
			patch.object(accounting, "_read", return_value=invoice),
			patch.dict(sys.modules, {"erpnext.accounts.doctype.payment_entry.payment_entry": mapper}),
		):
			self.assertRaises(
				ValueError,
				accounting.prepare_payment,
				"Company A",
				"Purchase Invoice",
				"PI-1",
				"Bank",
				50,
				"REF",
				"2027-01-01",
			)
		mapper.get_payment_entry.assert_not_called()

	def test_partial_manual_payment_maps_selected_bank_and_does_not_submit(self):
		invoice = MagicMock(company="Company A", docstatus=1, is_return=0, outstanding_amount=100)
		invoice.invoice_is_blocked.return_value = False
		bank = MagicMock(company="Company A", account_type="Bank", is_group=0, disabled=0)
		payment = MagicMock(doctype="Payment Entry")
		payment.name = "PE-1"
		mapper = SimpleNamespace(get_payment_entry=MagicMock(return_value=payment))
		with (
			patch.object(accounting, "_company", return_value=self.company),
			patch.object(accounting, "_read", side_effect=[invoice, bank]),
			patch.dict(sys.modules, {"erpnext.accounts.doctype.payment_entry.payment_entry": mapper}),
		):
			accounting.prepare_payment(
				"Company A", "Purchase Invoice", "PI-1", "Bank", 40, "REF", "2027-01-01"
			)
		self.assertEqual(mapper.get_payment_entry.call_args.kwargs["party_amount"], 40)
		self.assertEqual(mapper.get_payment_entry.call_args.kwargs["bank_account"], "Bank")
		payment.insert.assert_called_once_with()
		payment.submit.assert_not_called()

	def test_duplicate_payment_draft_blocks_retry(self):
		invoice = MagicMock(company="Company A", docstatus=1, is_return=0, outstanding_amount=100)
		bank = MagicMock(company="Company A", account_type="Cash", is_group=0, disabled=0)
		self.frappe.db.get_value.return_value = "HIDDEN-DRAFT"
		mapper = SimpleNamespace(get_payment_entry=MagicMock())
		with (
			patch.object(accounting, "_company", return_value=self.company),
			patch.object(accounting, "_read", side_effect=[invoice, bank]),
			patch.dict(sys.modules, {"erpnext.accounts.doctype.payment_entry.payment_entry": mapper}),
		):
			self.assertRaises(
				ValueError,
				accounting.prepare_payment,
				"Company A",
				"Sales Invoice",
				"SI-1",
				"Cash",
				40,
				"REF",
				"2027-01-01",
			)
		self.assertEqual(self.frappe.db.get_value.call_args.args[1]["reference_doctype"], "Sales Invoice")
		mapper.get_payment_entry.assert_not_called()

	def test_submitted_and_stale_payment_notes_cannot_be_overwritten(self):
		for status, modified in ((1, "old"), (0, "changed")):
			doc = MagicMock(company="Company A", docstatus=status, modified=modified)
			with (
				patch.object(accounting, "_company", return_value=self.company),
				patch.object(accounting, "_read", return_value=doc),
			):
				self.assertRaises(
					ValueError, accounting.save_payment_note, "Company A", "PE-1", "note", "old"
				)
			doc.save.assert_not_called()

	def test_receipt_upload_is_private_and_permission_checked(self):
		doc = MagicMock(company="Company A", docstatus=1)
		files = SimpleNamespace(
			save_file=MagicMock(
				return_value=SimpleNamespace(name="FILE-1", file_url="/private/files/receipt.pdf")
			)
		)
		with (
			patch.object(accounting, "_company", return_value=self.company),
			patch.object(accounting, "_read", return_value=doc) as read,
			patch.dict(sys.modules, {"frappe.utils.file_manager": files}),
		):
			accounting.attach_receipt(
				"Company A", "Payment Entry", "PE-1", "receipt.pdf", base64.b64encode(b"%PDF-1.7").decode()
			)
		read.assert_called_once_with("Payment Entry", "PE-1", "write")
		self.assertEqual(files.save_file.call_args.kwargs, {"is_private": 1})

	def test_receipts_reject_paths_html_and_invalid_base64(self):
		doc = MagicMock(company="Company A", docstatus=0)
		files = SimpleNamespace(save_file=MagicMock())
		with (
			patch.object(accounting, "_company", return_value=self.company),
			patch.object(accounting, "_read", return_value=doc),
			patch.dict(sys.modules, {"frappe.utils.file_manager": files}),
		):
			for filename, content in (
				("../receipt.pdf", "x"),
				("receipt.pdf", base64.b64encode(b"<html>").decode()),
				("receipt.pdf", "%%"),
			):
				self.assertRaises(
					ValueError,
					accounting.attach_receipt,
					"Company A",
					"Payment Entry",
					"PE-1",
					filename,
					content,
				)
		files.save_file.assert_not_called()

	def test_monthly_schedule_is_draft_only_and_uses_standard_scheduler(self):
		doc = MagicMock(
			company="Company A", docstatus=0, is_return=0, update_stock=0, bill_no=None, auto_repeat=None
		)
		doc.items = [Row(purchase_order=None, purchase_receipt=None, is_fixed_asset=0, item_code=None)]
		repeat = MagicMock(next_schedule_date="2099-02-01")
		repeat.name = "AR-1"
		self.frappe.get_doc.return_value = repeat
		with (
			patch.object(accounting, "_company", return_value=self.company),
			patch.object(accounting, "_read", return_value=doc),
		):
			accounting.create_monthly_schedule("Company A", "PI-TEMPLATE", "2099-01-01")
		values = self.frappe.get_doc.call_args.args[0]
		self.assertEqual(values["frequency"], "Monthly")
		self.assertEqual(values["submit_on_creation"], 0)
		self.assertEqual(values["notify_by_email"], 0)
		repeat.insert.assert_called_once_with()

	def test_monthly_schedule_rejects_stock_and_existing_bill_numbers(self):
		doc = MagicMock(
			company="Company A",
			docstatus=0,
			is_return=0,
			update_stock=0,
			bill_no="SUPPLIER-REF",
			auto_repeat=None,
		)
		with (
			patch.object(accounting, "_company", return_value=self.company),
			patch.object(accounting, "_read", return_value=doc),
		):
			self.assertRaises(
				ValueError, accounting.create_monthly_schedule, "Company A", "PI-1", "2099-01-01"
			)
			doc.bill_no = None
			doc.items = [Row(purchase_order="PO-1", purchase_receipt=None, is_fixed_asset=0, item_code=None)]
			self.assertRaises(
				ValueError, accounting.create_monthly_schedule, "Company A", "PI-1", "2099-01-01"
			)
		self.frappe.get_doc.assert_not_called()

	def test_repeat_list_requires_bill_permission(self):
		self.frappe.has_permission.side_effect = lambda dt, ptype, **kw: dt != "Purchase Invoice"
		with patch.object(accounting, "_company", return_value=self.company):
			self.assertEqual(accounting.get_table("Company A", view="recurring")["rows"], [])
		self.frappe.get_list.assert_not_called()

	def test_default_bank_cannot_cross_company(self):
		doc = MagicMock(company="Company B", disabled=0, is_company_account=1)
		with (
			patch.object(accounting, "_company", return_value=self.company),
			patch.object(accounting, "_read", return_value=doc),
		):
			self.assertRaises(ValueError, accounting.set_default_bank, "Company A", "BANK-1")
		doc.save.assert_not_called()

	def test_resuming_schedule_cannot_duplicate_an_active_template(self):
		repeat = MagicMock(
			reference_doctype="Purchase Invoice",
			frequency="Monthly",
			submit_on_creation=0,
			reference_document="PI-TEMPLATE",
		)
		repeat.name = "AR-OLD"
		source = MagicMock(company="Company A")
		source.name = "PI-TEMPLATE"
		self.frappe.db.exists.return_value = "AR-NEW"
		with (
			patch.object(accounting, "_company", return_value=self.company),
			patch.object(accounting, "_read", side_effect=[repeat, source]) as read,
		):
			self.assertRaises(ValueError, accounting.toggle_schedule, "Company A", repeat.name, 0)
		read.assert_any_call("Purchase Invoice", "PI-TEMPLATE", "write", lock=True)
		repeat.save.assert_not_called()

	def test_cashflow_excludes_credit_card_liability_ledgers(self):
		self.frappe.get_list.return_value = []
		with patch.object(
			accounting,
			"_accounts",
			return_value=[Row(name="Card liability", root_type="Liability", account_currency="USD")],
		):
			self.assertEqual(accounting._cashflow(self.company, "2027-01-01", "2027-01-31")["rows"], [])
		self.frappe.get_list.assert_not_called()

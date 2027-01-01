# Copyright (c) 2026, ESAFE and contributors
# License: GNU General Public License v3. See license.txt

"""Guided purchasing using standard v16 documents; no alternate stock or accounting ledger."""

from math import isfinite

import frappe
from frappe import _
from frappe.utils import flt, getdate

from erpnext.ebos.sales import _action, _linked


@frappe.whitelist()
def list_purchase_orders(search="", company=None, start=0):
	from frappe.utils import cint

	from erpnext.ebos.api import check_access

	check_access()
	if (
		not isinstance(search, str)
		or len(search) > 120
		or (company is not None and not isinstance(company, str))
	):
		frappe.throw(_("Enter a valid order or supplier search."))
	frappe.has_permission("Purchase Order", "read", throw=True)
	start = max(0, cint(start))
	rows = frappe.get_list(
		"Purchase Order",
		filters={"company": company} if company else {},
		or_filters={"name": ["like", f"%{search}%"], "supplier": ["like", f"%{search}%"]} if search else None,
		fields=["name", "supplier", "status", "per_received", "per_billed"],
		order_by="modified desc",
		limit_start=start,
		limit_page_length=21,
	)
	return {"orders": rows[:20], "has_more": len(rows) > 20, "start": start}


def _order(name, lock=False):
	from erpnext.ebos.api import check_access

	check_access()
	if not isinstance(name, str) or not name:
		frappe.throw(_("Select a Purchase Order."))
	doc = frappe.get_doc("Purchase Order", name, for_update=lock)
	doc.check_permission("read")
	return doc


def _receipt_required(order):
	return any(
		item.is_fixed_asset or frappe.get_cached_value("Item", item.item_code, "is_stock_item") != 0
		for item in order.items
	)


def _bill_blocked(row):
	return bool(row.on_hold and (not row.release_date or getdate(row.release_date) > getdate()))


def _documents(order):
	receipts = _linked(
		"Purchase Receipt",
		"Purchase Receipt Item",
		"purchase_order",
		[order.name],
		["status", "posting_date", "is_return", "per_billed"],
	)
	invoices = _linked(
		"Purchase Invoice",
		"Purchase Invoice Item",
		"purchase_order",
		[order.name],
		[
			"status",
			"posting_date",
			"currency",
			"party_account_currency",
			"grand_total",
			"outstanding_amount",
			"is_return",
			"on_hold",
			"release_date",
		],
	)
	payments = _linked(
		"Payment Entry",
		"Payment Entry Reference",
		"reference_name",
		[row.name for row in invoices],
		["status", "posting_date", "payment_type"],
		extra_filters=[["Payment Entry Reference", "reference_doctype", "=", "Purchase Invoice"]],
	)
	return receipts, invoices, payments


def _draft_exists(doctype, child, field, value, lock=False):
	# Only a yes/no guard uses unfiltered existence: never disclose another user's draft identifiers.
	filters = {field: value, "parenttype": doctype, "docstatus": 0}
	if child == "Payment Entry Reference":
		filters["reference_doctype"] = "Purchase Invoice"
	return bool(
		frappe.db.get_value(child, filters, "name", for_update=True)
		if lock
		else frappe.db.exists(child, filters)
	)


@frappe.whitelist()
def get_purchase_journey(name):
	return _journey(_order(name))


def _journey(order):
	receipts, invoices, payments = _documents(order)
	receipt_required = _receipt_required(order)
	advanced_receiving = bool(
		order.is_subcontracted or any(item.delivered_by_supplier for item in order.items)
	)
	active = order.docstatus == 1 and order.status not in ("Closed", "On Hold", "Cancelled")
	actions = []
	if active and not advanced_receiving:
		if receipt_required and flt(order.per_received) < 100:
			actions.append(
				_action(
					"receive",
					"Receive goods",
					"Purchase Receipt",
					order.name,
					_draft_exists("Purchase Receipt", "Purchase Receipt Item", "purchase_order", order.name),
				)
			)
		# Bill received quantities first; service-only orders can be billed directly.
		if not receipt_required:
			if flt(order.per_billed) < 100:
				actions.append(
					_action(
						"bill_order",
						"Prepare supplier bill",
						"Purchase Invoice",
						order.name,
						_draft_exists(
							"Purchase Invoice", "Purchase Invoice Item", "purchase_order", order.name
						),
					)
				)
		else:
			for row in receipts:
				if (
					row.docstatus == 1
					and not row.is_return
					and row.status != "Closed"
					and flt(row.per_billed) < 100
				):
					actions.append(
						_action(
							"bill_receipt",
							_("Bill receipt {0}").format(row.name),
							"Purchase Invoice",
							row.name,
							_draft_exists(
								"Purchase Invoice", "Purchase Invoice Item", "purchase_order", order.name
							),
						)
					)
	# Closing fulfillment must not prevent paying an existing invoice.
	if order.docstatus == 1:
		for row in invoices:
			if row.docstatus == 1 and not row.is_return and flt(row.outstanding_amount) > 0:
				action = _action(
					"payment",
					_("Prepare supplier payment for {0}").format(row.name),
					"Payment Entry",
					row.name,
					_draft_exists("Payment Entry", "Payment Entry Reference", "reference_name", row.name),
					amount=row.outstanding_amount,
					currency=row.party_account_currency or row.currency,
				)
				if _bill_blocked(row):
					action.update(
						enabled=False,
						reason=_("This supplier bill is on hold. Review its release date before payment."),
					)
				actions.append(action)
	return {
		"order": {
			key: order.get(key)
			for key in (
				"name",
				"supplier",
				"company",
				"currency",
				"grand_total",
				"docstatus",
				"status",
				"per_received",
				"per_billed",
			)
		},
		"receipt_required": receipt_required,
		"receipts": receipts,
		"invoices": invoices,
		"payments": payments,
		"actions": actions,
		"notice": (
			_("Use the advanced purchasing forms for subcontracting or supplier-direct delivery. ")
			if advanced_receiving
			else ""
		)
		+ _(
			"Review and submit drafts in the full form. Refresh this journey after changes. Balances may include credits, write-offs, or reconciliation; they are not a cash-paid total. Only permitted linked documents are shown."
		),
	}


@frappe.whitelist(methods=["POST"])
def prepare_purchase_step(
	name, kind, source, amount=None, reference_no=None, reference_date=None, bill_no=None, bill_date=None
):
	order = _order(name, lock=True)
	# Serialize ebos requests for an order; re-read permissions/state under the transaction lock.
	journey = _journey(order)
	action = next((a for a in journey["actions"] if a["kind"] == kind and a["source"] == source), None)
	if not action or not action["enabled"]:
		frappe.throw(
			_("This action is no longer available. Refresh the journey and review existing documents.")
		)
	if kind in ("receive", "bill_order"):
		from erpnext.buying.doctype.purchase_order.purchase_order import (
			make_purchase_invoice,
			make_purchase_receipt,
		)

		if _draft_exists(
			"Purchase Receipt" if kind == "receive" else "Purchase Invoice",
			"Purchase Receipt Item" if kind == "receive" else "Purchase Invoice Item",
			"purchase_order",
			order.name,
			lock=True,
		):
			frappe.throw(_("An existing draft needs review before preparing another."))
		doc = make_purchase_receipt(order.name) if kind == "receive" else make_purchase_invoice(order.name)
	elif kind == "bill_receipt":
		from erpnext.stock.doctype.purchase_receipt.purchase_receipt import make_purchase_invoice

		receipt = frappe.get_doc("Purchase Receipt", source, for_update=True)
		receipt.check_permission("read")
		if (
			receipt.docstatus != 1
			or receipt.is_return
			or receipt.status == "Closed"
			or flt(receipt.per_billed) >= 100
			or _draft_exists(
				"Purchase Invoice", "Purchase Invoice Item", "purchase_receipt", source, lock=True
			)
		):
			frappe.throw(_("Refresh the journey: this receipt is not available for invoicing."))
		doc = make_purchase_invoice(source)
	elif kind == "payment":
		from erpnext.accounts.doctype.payment_entry.payment_entry import (
			get_bank_cash_account,
			get_payment_entry,
		)

		invoice = frappe.get_doc("Purchase Invoice", source, for_update=True)
		invoice.check_permission("read")
		# Also serialize payment preparation when an invoice spans multiple orders.
		if (
			invoice.docstatus != 1
			or invoice.is_return
			or invoice.invoice_is_blocked()
			or flt(invoice.outstanding_amount) <= 0
			or _draft_exists("Payment Entry", "Payment Entry Reference", "reference_name", source, lock=True)
		):
			frappe.throw(
				_(
					"Refresh the journey: this supplier bill is settled, on hold, or already has a payment draft."
				)
			)
		amount = flt(amount) if amount not in (None, "") else flt(invoice.outstanding_amount)
		if not isfinite(amount) or amount <= 0 or amount > flt(invoice.outstanding_amount):
			frappe.throw(
				_("Enter a payment amount greater than zero and no higher than the outstanding balance.")
			)
		if (
			not isinstance(reference_no, str)
			or not reference_no.strip()
			or len(reference_no) > 140
			or not isinstance(reference_date, str)
			or not reference_date
		):
			frappe.throw(_("Enter the actual payment reference and date."))
		if not get_bank_cash_account(invoice, None):
			frappe.throw(_("Set a default bank or cash account for this company before preparing a payment."))
		doc = get_payment_entry(
			"Purchase Invoice", source, party_amount=amount, reference_date=getdate(reference_date)
		)
		doc.reference_no = reference_no.strip()
	else:
		frappe.throw(_("Unknown purchasing action."))
	if kind in ("bill_order", "bill_receipt"):
		if (
			not isinstance(bill_no, str)
			or not bill_no.strip()
			or len(bill_no) > 140
			or not isinstance(bill_date, str)
			or not bill_date
		):
			frappe.throw(_("Enter the supplier's bill number and bill date."))
		doc.bill_no = bill_no.strip()
		doc.bill_date = getdate(bill_date)
	doc.check_permission("create")
	doc.insert()
	return {"doctype": doc.doctype, "name": doc.name}

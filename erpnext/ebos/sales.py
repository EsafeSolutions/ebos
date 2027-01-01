# Copyright (c) 2026, ESAFE and contributors
# License: GNU General Public License v3. See license.txt

"""Guided sales using standard v16 documents; no alternate stock or accounting ledger."""

from math import isfinite

import frappe
from frappe import _
from frappe.utils import flt, getdate


@frappe.whitelist()
def list_sales_orders(search="", company=None, start=0):
	from frappe.utils import cint

	from erpnext.ebos.api import check_access

	check_access()
	if (
		not isinstance(search, str)
		or len(search) > 120
		or (company is not None and not isinstance(company, str))
	):
		frappe.throw(_("Enter a valid order or customer search."))
	frappe.has_permission("Sales Order", "read", throw=True)
	start = max(0, cint(start))
	rows = frappe.get_list(
		"Sales Order",
		filters={"company": company} if company else {},
		or_filters={"name": ["like", f"%{search}%"], "customer": ["like", f"%{search}%"]} if search else None,
		fields=["name", "customer", "status", "per_delivered", "per_billed"],
		order_by="modified desc",
		limit_start=start,
		limit_page_length=21,
	)
	return {"orders": rows[:20], "has_more": len(rows) > 20, "start": start}


def _order(name, lock=False):
	from erpnext.ebos.api import check_access

	check_access()
	if not isinstance(name, str) or not name:
		frappe.throw(_("Select a Sales Order."))
	doc = frappe.get_doc("Sales Order", name, for_update=lock)
	doc.check_permission("read")
	return doc


def _linked(doctype, child, field, names, fields, extra_filters=None):
	if not names or not frappe.has_permission(doctype, "read"):
		return []
	rows = frappe.get_list(
		doctype,
		filters=[[child, field, "in", names], *(extra_filters or [])],
		fields=["name", "docstatus", "modified", *fields],
		distinct=True,
		limit_page_length=0,
	)
	# Frappe may drop SQL ordering for DISTINCT joins on PostgreSQL.
	return sorted(rows, key=lambda row: (str(row.modified or ""), row.name), reverse=True)


def _documents(order):
	deliveries = _linked(
		"Delivery Note",
		"Delivery Note Item",
		"against_sales_order",
		[order.name],
		["status", "posting_date", "is_return", "per_billed"],
	)
	invoices = _linked(
		"Sales Invoice",
		"Sales Invoice Item",
		"sales_order",
		[order.name],
		[
			"status",
			"posting_date",
			"currency",
			"party_account_currency",
			"grand_total",
			"outstanding_amount",
			"is_return",
		],
	)
	payments = _linked(
		"Payment Entry",
		"Payment Entry Reference",
		"reference_name",
		[row.name for row in invoices],
		["status", "posting_date", "payment_type"],
		extra_filters=[["Payment Entry Reference", "reference_doctype", "=", "Sales Invoice"]],
	)
	return deliveries, invoices, payments


def _draft_exists(doctype, child, field, value, lock=False):
	# Only a yes/no guard uses unfiltered existence: never disclose another user's draft identifiers.
	filters = {field: value, "parenttype": doctype, "docstatus": 0}
	if child == "Payment Entry Reference":
		filters["reference_doctype"] = "Sales Invoice"
	return bool(
		frappe.db.get_value(child, filters, "name", for_update=True)
		if lock
		else frappe.db.exists(child, filters)
	)


@frappe.whitelist()
def get_sales_journey(name):
	return _journey(_order(name))


def _journey(order):
	deliveries, invoices, payments = _documents(order)
	active = order.docstatus == 1 and order.status not in ("Closed", "On Hold", "Cancelled")
	actions = []
	if active:
		if not order.skip_delivery_note and flt(order.per_delivered) < 100:
			actions.append(
				_action(
					"delivery",
					"Prepare delivery",
					"Delivery Note",
					order.name,
					_draft_exists("Delivery Note", "Delivery Note Item", "against_sales_order", order.name),
				)
			)
		# Invoice delivered quantities first; services may invoice directly from the order.
		if order.skip_delivery_note:
			if flt(order.per_billed) < 100:
				actions.append(
					_action(
						"invoice_order",
						"Prepare invoice",
						"Sales Invoice",
						order.name,
						_draft_exists("Sales Invoice", "Sales Invoice Item", "sales_order", order.name),
					)
				)
		else:
			for row in deliveries:
				if (
					row.docstatus == 1
					and not row.is_return
					and row.status != "Closed"
					and flt(row.per_billed) < 100
				):
					actions.append(
						_action(
							"invoice_delivery",
							_("Invoice {0}").format(row.name),
							"Sales Invoice",
							row.name,
							_draft_exists("Sales Invoice", "Sales Invoice Item", "sales_order", order.name),
						)
					)
	# Closing fulfillment must not prevent collecting an existing invoice.
	if order.docstatus == 1:
		for row in invoices:
			if row.docstatus == 1 and not row.is_return and flt(row.outstanding_amount) > 0:
				actions.append(
					_action(
						"payment",
						_("Record payment for {0}").format(row.name),
						"Payment Entry",
						row.name,
						_draft_exists("Payment Entry", "Payment Entry Reference", "reference_name", row.name),
						amount=row.outstanding_amount,
						currency=row.party_account_currency or row.currency,
					)
				)
	return {
		"order": {
			key: order.get(key)
			for key in (
				"name",
				"customer",
				"company",
				"currency",
				"grand_total",
				"docstatus",
				"status",
				"per_delivered",
				"per_billed",
				"skip_delivery_note",
			)
		},
		"deliveries": deliveries,
		"invoices": invoices,
		"payments": payments,
		"actions": actions,
		"notice": _(
			"Review and submit drafts in the full form. Refresh this journey after changes. Balances may include credits, write-offs, or reconciliation; they are not a cash-received total. Only permitted linked documents are shown."
		),
	}


def _action(kind, label, doctype, source, draft, **details):
	allowed = frappe.has_permission(doctype, "create") and frappe.has_permission(doctype, "read")
	return {
		**details,
		"kind": kind,
		"label": label,
		"source": source,
		"enabled": bool(allowed and not draft),
		"reason": _("An existing draft needs review before preparing another.")
		if draft
		else (_("You need read and create permission for this document.") if not allowed else ""),
	}


@frappe.whitelist(methods=["POST"])
def prepare_sales_step(name, kind, source, amount=None, reference_no=None, reference_date=None):
	order = _order(name, lock=True)
	# Serialize ebos requests for an order; re-read permissions/state under the transaction lock.
	journey = _journey(order)
	action = next((a for a in journey["actions"] if a["kind"] == kind and a["source"] == source), None)
	if not action or not action["enabled"]:
		frappe.throw(
			_("This action is no longer available. Refresh the journey and review existing documents.")
		)
	if kind in ("delivery", "invoice_order"):
		from erpnext.selling.doctype.sales_order.sales_order import make_delivery_note, make_sales_invoice

		if _draft_exists(
			"Delivery Note" if kind == "delivery" else "Sales Invoice",
			"Delivery Note Item" if kind == "delivery" else "Sales Invoice Item",
			"against_sales_order" if kind == "delivery" else "sales_order",
			order.name,
			lock=True,
		):
			frappe.throw(_("An existing draft needs review before preparing another."))
		doc = make_delivery_note(order.name) if kind == "delivery" else make_sales_invoice(order.name)
	elif kind == "invoice_delivery":
		from erpnext.stock.doctype.delivery_note.delivery_note import make_sales_invoice

		delivery = frappe.get_doc("Delivery Note", source, for_update=True)
		delivery.check_permission("read")
		if (
			delivery.docstatus != 1
			or delivery.is_return
			or delivery.status == "Closed"
			or flt(delivery.per_billed) >= 100
			or _draft_exists("Sales Invoice", "Sales Invoice Item", "delivery_note", source, lock=True)
		):
			frappe.throw(_("Refresh the journey: this delivery is not available for invoicing."))
		doc = make_sales_invoice(source)
	elif kind == "payment":
		from erpnext.accounts.doctype.payment_entry.payment_entry import (
			get_bank_cash_account,
			get_payment_entry,
		)

		invoice = frappe.get_doc("Sales Invoice", source, for_update=True)
		invoice.check_permission("read")
		# Also serialize payment preparation when an invoice spans multiple orders.
		if (
			invoice.docstatus != 1
			or invoice.is_return
			or flt(invoice.outstanding_amount) <= 0
			or _draft_exists("Payment Entry", "Payment Entry Reference", "reference_name", source, lock=True)
		):
			frappe.throw(_("Refresh the journey: this invoice is settled or already has a payment draft."))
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
			"Sales Invoice", source, party_amount=amount, reference_date=getdate(reference_date)
		)
		doc.reference_no = reference_no.strip()
	else:
		frappe.throw(_("Unknown sales action."))
	doc.check_permission("create")
	doc.insert()
	return {"doctype": doc.doctype, "name": doc.name}

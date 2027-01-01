# Copyright (c) 2026, ESAFE and contributors
# License: GNU General Public License v3. See license.txt

"""Permission-aware accounting tables backed by standard v16 documents and posted GL."""

import base64
from collections import defaultdict
from math import isfinite

import frappe
from frappe import _
from frappe.utils import cint, flt, getdate

from erpnext.ebos.api import check_access

INVOICES = {"bills": "Purchase Invoice", "receivables": "Sales Invoice"}
PAGE_SIZE = 40


def _company(name):
	check_access()
	if not isinstance(name, str) or not name:
		frappe.throw(_("Select a company first."))
	doc = frappe.get_doc("Company", name)
	doc.check_permission("read")
	return doc


def _read(doctype, name, permission="read", lock=False):
	if not isinstance(name, str) or not name:
		frappe.throw(_("Select a valid document."))
	doc = frappe.get_doc(doctype, name, for_update=lock)
	doc.check_permission(permission)
	return doc


def _positive(value):
	value = flt(value)
	if not isfinite(value) or value <= 0:
		frappe.throw(_("Enter a positive, finite amount."))
	return value


def _dates(start, end):
	start, end = getdate(start), getdate(end)
	if end < start or (end - start).days > 366:
		frappe.throw(_("Choose a date range of no more than 366 days, with the start before the end."))
	return start, end


def _accounts(company, types=("Bank", "Cash"), include_disabled=False):
	if not frappe.has_permission("Account", "read"):
		return []
	filters = {"company": company, "is_group": 0}
	if not include_disabled:
		filters["disabled"] = 0
	if types:
		filters["account_type"] = ["in", list(types)]
	return frappe.get_list(
		"Account",
		filters=filters,
		fields=["name", "account_name", "account_currency", "account_type", "root_type"],
		order_by="name",
		limit_page_length=0,
	)


@frappe.whitelist()
def get_options(company):
	doc = _company(company)
	accounts = _accounts(company, types=None)
	return {
		"company": company,
		"currency": doc.default_currency,
		"country": doc.country,
		"accounts": [a for a in accounts if a.account_type in ("Bank", "Cash")],
		"expenses": [a for a in accounts if a.root_type == "Expense"],
		"banks": frappe.get_list("Bank", pluck="name", order_by="name", limit_page_length=0)
		if frappe.has_permission("Bank", "read")
		else [],
		"currencies": frappe.get_list(
			"Currency", filters={"enabled": 1}, pluck="name", order_by="name", limit_page_length=0
		)
		if frappe.has_permission("Currency", "read")
		else [doc.default_currency],
		"can_template": bool(frappe.has_permission("Purchase Invoice", "create")),
		"can_repeat": bool(frappe.has_permission("Auto Repeat", "create")),
		"can_bank": bool(frappe.has_permission("Bank Account", "create")),
		"can_bank_name": bool(frappe.has_permission("Bank", "create")),
		"can_payment": bool(frappe.has_permission("Payment Entry", "create")),
		"can_payment_write": bool(frappe.has_permission("Payment Entry", "write")),
		"can_file": bool(frappe.has_permission("File", "create")),
		"can_bank_manage": bool(
			frappe.has_permission("Bank Account", "write") and frappe.has_permission("Company", "write")
		),
		"can_repeat_write": bool(frappe.has_permission("Auto Repeat", "write")),
		"views": [
			key
			for key, dt in {
				**INVOICES,
				"payments": "Payment Entry",
				"banks": "Bank Account",
				"recurring": "Auto Repeat",
				"cashflow": "GL Entry",
			}.items()
			if frappe.has_permission(dt, "read")
		],
	}


@frappe.whitelist()
def get_table(
	company, view="bills", start_date=None, end_date=None, search="", start=0, sort="", direction="desc"
):
	company_doc = _company(company)
	if not isinstance(search, str) or len(search) > 120:
		frappe.throw(_("Keep the search to 120 characters."))
	start = max(0, cint(start))
	if view == "cashflow":
		return _cashflow(company_doc, start_date, end_date, start)
	if view == "banks":
		return _banks(company_doc)
	filters = {"company": company}
	or_filters = None
	if view in INVOICES:
		doctype = INVOICES[view]
		party = "supplier" if view == "bills" else "customer"
		fields = [
			"name",
			"posting_date",
			"due_date",
			party,
			"currency",
			"party_account_currency",
			"grand_total",
			"outstanding_amount",
			"docstatus",
			"status",
			"is_return",
			"modified",
		]
		if view == "bills":
			fields += ["bill_no", "on_hold"]
		search_fields = ["name", party]
	elif view == "payments":
		doctype = "Payment Entry"
		fields = [
			"name",
			"posting_date",
			"payment_type",
			"party",
			"paid_from",
			"paid_to",
			"paid_from_account_currency",
			"paid_to_account_currency",
			"paid_amount",
			"received_amount",
			"reference_no",
			"reference_date",
			"docstatus",
			"status",
			"remarks",
			"modified",
		]
		search_fields = ["name", "party", "reference_no"]
	elif view == "recurring":
		doctype = "Auto Repeat"
		# Both schedule permission and source bill permission must apply.
		if not frappe.has_permission("Purchase Invoice", "read"):
			return {"rows": [], "has_more": False, "start": start}
		sources = frappe.get_list("Purchase Invoice", filters=filters, pluck="name", limit_page_length=0)
		if not sources:
			return {"rows": [], "has_more": False, "start": start}
		filters = {
			"reference_doctype": "Purchase Invoice",
			"reference_document": ["in", sources],
			"frequency": "Monthly",
		}
		fields = [
			"name",
			"reference_document",
			"start_date",
			"end_date",
			"next_schedule_date",
			"disabled",
			"status",
			"submit_on_creation",
			"modified",
		]
		search_fields = ["name", "reference_document"]
	else:
		frappe.throw(_("Unknown accounting table."))
	frappe.has_permission(doctype, "read", throw=True)
	if view != "recurring":
		begin, end = _dates(start_date, end_date)
		filters["posting_date"] = ["between", [begin, end]]
	if search:
		or_filters = {field: ["like", f"%{search}%"] for field in search_fields}
	allowed_sort = [f for f in fields if f not in ("remarks",)]
	sort = sort if sort in allowed_sort else ("next_schedule_date" if view == "recurring" else "posting_date")
	direction = "asc" if direction == "asc" else "desc"
	rows = frappe.get_list(
		doctype,
		filters=filters,
		or_filters=or_filters,
		fields=fields,
		order_by=f"{sort} {direction}, name {direction}",
		limit_start=start,
		limit_page_length=PAGE_SIZE + 1,
	)
	return {
		"rows": rows[:PAGE_SIZE],
		"has_more": len(rows) > PAGE_SIZE,
		"start": start,
		"doctype": doctype,
		"can_create": bool(frappe.has_permission(doctype, "create")),
	}


def _banks(company):
	accounts = _accounts(company.name, include_disabled=True)
	allowed = {a.name: a for a in accounts}
	rows = []
	if allowed and frappe.has_permission("Bank Account", "read"):
		rows = frappe.get_list(
			"Bank Account",
			filters={"company": company.name, "is_company_account": 1, "account": ["in", list(allowed)]},
			fields=["name", "account_name", "bank", "account", "bank_account_no", "is_default", "disabled"],
			order_by="name",
			limit_page_length=0,
		)
	for row in rows:
		number = row.pop("bank_account_no") or ""
		row["number_mask"] = f"…{number[-4:]}" if number else "—"
		row["currency"] = allowed[row.account].account_currency or company.default_currency
		row["balance"] = None
	if allowed and frappe.has_permission("GL Entry", "read"):
		filters, books = _ledger_filters(company, list(allowed))
		balances = frappe.get_list(
			"GL Entry",
			filters={**filters, "posting_date": ["<=", getdate()]},
			or_filters=books,
			fields=[
				"account",
				{"SUM": "debit_in_account_currency", "as": "debit"},
				{"SUM": "credit_in_account_currency", "as": "credit"},
			],
			group_by="account",
			order_by="account",
			limit_page_length=0,
		)
		amounts = {row.account: flt(row.debit) - flt(row.credit) for row in balances}
		for row in rows:
			row["balance"] = amounts.get(row.account, 0)
	return {"rows": rows, "has_more": False, "start": 0, "doctype": "Bank Account"}


def _ledger_filters(company, accounts):
	filters = {"company": company.name, "account": ["in", accounts], "is_cancelled": 0}
	if company.default_finance_book:
		return filters, [
			["finance_book", "is", "not set"],
			["finance_book", "=", company.default_finance_book],
		]
	filters["finance_book"] = ["is", "not set"]
	return filters, None


def _cashflow(company, start_date, end_date, start=0):
	begin, end = _dates(start_date, end_date)
	frappe.has_permission("GL Entry", "read", throw=True)
	accounts = [a for a in _accounts(company.name, include_disabled=True) if a.root_type == "Asset"]
	if not accounts:
		return {"rows": [], "summary": [], "has_more": False, "start": start}
	filters, book_filters = _ledger_filters(company, [a.name for a in accounts])
	fields = [
		"account",
		{"SUM": "debit_in_account_currency", "as": "inflow"},
		{"SUM": "credit_in_account_currency", "as": "outflow"},
	]
	opening = frappe.get_list(
		"GL Entry",
		filters={**filters, "posting_date": ["<", begin]},
		or_filters=book_filters,
		fields=fields,
		group_by="account",
		order_by="account",
		limit_page_length=0,
	)
	movements = frappe.get_list(
		"GL Entry",
		filters={**filters, "posting_date": ["between", [begin, end]]},
		or_filters=book_filters,
		fields=[*fields, "posting_date", "is_opening"],
		group_by="account, posting_date, is_opening",
		order_by="account, posting_date, is_opening",
		limit_page_length=0,
	)
	return _flow_rows(accounts, opening, movements, company.default_currency, start)


def _flow_rows(accounts, opening, movements, base_currency, start):
	balances = {a.name: 0.0 for a in accounts}
	for row in opening:
		balances[row.account] = flt(row.inflow) - flt(row.outflow)
	lookup = {a.name: a for a in accounts}
	summary = defaultdict(
		lambda: {"opening": 0.0, "inflow": 0.0, "outflow": 0.0, "adjustment": 0.0, "closing": 0.0}
	)
	for name, amount in balances.items():
		summary[lookup[name].account_currency or base_currency]["opening"] += amount
	rows = []
	for row in sorted(
		movements, key=lambda r: (str(r.posting_date), r.account, 0 if r.is_opening == "Yes" else 1)
	):
		currency = lookup[row.account].account_currency or base_currency
		before = balances[row.account]
		change = flt(row.inflow) - flt(row.outflow)
		adjustment = change if row.is_opening == "Yes" else 0
		inflow, outflow = (0, 0) if row.is_opening == "Yes" else (flt(row.inflow), flt(row.outflow))
		balances[row.account] += change
		for key, value in (("inflow", inflow), ("outflow", outflow), ("adjustment", adjustment)):
			summary[currency][key] += value
		rows.append(
			{
				"posting_date": row.posting_date,
				"account": row.account,
				"currency": currency,
				"opening": before,
				"inflow": inflow,
				"outflow": outflow,
				"adjustment": adjustment,
				"closing": balances[row.account],
			}
		)
	for name, amount in balances.items():
		summary[lookup[name].account_currency or base_currency]["closing"] += amount
	return {
		"rows": rows[start : start + PAGE_SIZE],
		"summary": [{"currency": c, **v} for c, v in sorted(summary.items())],
		"has_more": start + PAGE_SIZE < len(rows),
		"start": start,
	}


@frappe.whitelist(methods=["POST"])
def prepare_payment(company, doctype, name, account, amount, reference_no, reference_date):
	from erpnext.accounts.doctype.payment_entry.payment_entry import get_payment_entry

	_company(company)
	if doctype not in INVOICES.values():
		frappe.throw(_("Choose a customer invoice or supplier bill."))
	doc = _read(doctype, name, lock=True)
	if doc.company != company or doc.docstatus != 1 or doc.is_return or flt(doc.outstanding_amount) <= 0:
		frappe.throw(_("Select a submitted, outstanding invoice in this company."))
	if doctype == "Purchase Invoice" and doc.invoice_is_blocked():
		frappe.throw(_("This supplier bill is on hold."))
	frappe.has_permission("Payment Entry", "create", throw=True)
	frappe.has_permission("Payment Entry", "read", throw=True)
	bank = _read("Account", account)
	if bank.company != company or bank.account_type not in ("Bank", "Cash") or bank.is_group or bank.disabled:
		frappe.throw(_("Select an active bank or cash ledger in this company."))
	amount = _positive(amount)
	if amount > flt(doc.outstanding_amount):
		frappe.throw(_("The payment cannot exceed the outstanding balance."))
	if (
		not isinstance(reference_no, str)
		or not reference_no.strip()
		or len(reference_no) > 140
		or not reference_date
	):
		frappe.throw(_("Enter the actual payment reference and date."))
	if frappe.db.get_value(
		"Payment Entry Reference",
		{"reference_doctype": doctype, "reference_name": name, "docstatus": 0},
		"name",
		for_update=True,
	):
		frappe.throw(_("Review the existing payment draft before preparing another."))
	payment = get_payment_entry(
		doctype, name, bank_account=account, party_amount=amount, reference_date=getdate(reference_date)
	)
	payment.reference_no = reference_no.strip()
	payment.insert()
	return {"doctype": payment.doctype, "name": payment.name}


@frappe.whitelist(methods=["POST"])
def save_payment_note(company, name, note, modified):
	_company(company)
	doc = _read("Payment Entry", name, "write", lock=True)
	if doc.company != company or doc.docstatus != 0 or str(doc.modified) != str(modified):
		frappe.throw(_("Only unchanged drafts can be edited here. Refresh the table."))
	if not isinstance(note, str) or len(note) > 500:
		frappe.throw(_("Keep notes to 500 characters."))
	doc.custom_remarks = 1
	doc.remarks = note
	doc.save()
	return {"modified": doc.modified}


@frappe.whitelist(methods=["POST"])
def create_bank(company, bank_name):
	_company(company)
	if not isinstance(bank_name, str) or not bank_name.strip() or len(bank_name) > 140:
		frappe.throw(_("Enter a bank name."))
	doc = frappe.get_doc({"doctype": "Bank", "bank_name": bank_name.strip()})
	doc.insert()
	return {"name": doc.name}


@frappe.whitelist(methods=["POST"])
def create_bank_account(company, account, account_name, bank, bank_account_no=""):
	_company(company)
	ledger = _read("Account", account, lock=True)
	_read("Bank", bank)
	if ledger.company != company or ledger.account_type != "Bank" or ledger.is_group or ledger.disabled:
		frappe.throw(_("Choose an active bank ledger in this company."))
	if frappe.db.exists("Bank Account", {"account": account}):
		frappe.throw(_("This ledger already has a bank account. Review the existing setup."))
	if (
		not isinstance(account_name, str)
		or not account_name.strip()
		or len(account_name) > 140
		or not isinstance(bank_account_no, str)
		or len(bank_account_no) > 100
	):
		frappe.throw(_("Enter a valid account label and bank account number."))
	doc = frappe.get_doc(
		{
			"doctype": "Bank Account",
			"is_company_account": 1,
			"company": company,
			"account": account,
			"account_name": account_name.strip(),
			"bank": bank,
			"bank_account_no": bank_account_no,
		}
	)
	doc.insert()
	return {"name": doc.name}


@frappe.whitelist(methods=["POST"])
def set_default_bank(company, name):
	company_doc = _company(company)
	company_doc.check_permission("write")
	doc = _read("Bank Account", name, "write")
	if doc.company != company or not doc.is_company_account or doc.disabled:
		frappe.throw(_("Choose an active company bank account."))
	ledger = _read("Account", doc.account)
	if ledger.company != company or ledger.disabled or ledger.is_group or ledger.account_type != "Bank":
		frappe.throw(_("Review this account's bank ledger first."))
	doc.is_default = 1
	doc.save()
	company_doc.default_bank_account = doc.account
	company_doc.save()
	return {"name": doc.name}


@frappe.whitelist(methods=["POST"])
def create_expense_template(
	company, supplier, expense_account, currency, amount, conversion_rate, description
):
	company_doc = _company(company)
	_read("Supplier", supplier)
	_read("Currency", currency)
	account = _read("Account", expense_account)
	if account.company != company or account.root_type != "Expense" or account.is_group or account.disabled:
		frappe.throw(_("Choose an active expense ledger in this company."))
	if not isinstance(description, str) or not description.strip() or len(description) > 140:
		frappe.throw(_("Describe the monthly expense in 140 characters."))
	amount, rate = _positive(amount), _positive(conversion_rate)
	if currency == company_doc.default_currency:
		rate = 1
	doc = frappe.get_doc(
		{
			"doctype": "Purchase Invoice",
			"company": company,
			"supplier": supplier,
			"currency": currency,
			"conversion_rate": rate,
			"update_stock": 0,
			"remarks": f"ebos expense template: {description.strip()}",
			"items": [
				{
					"item_name": description.strip(),
					"description": description.strip(),
					"qty": 1,
					"uom": "Nos",
					"conversion_factor": 1,
					"rate": amount,
					"expense_account": expense_account,
					"cost_center": company_doc.cost_center,
				}
			],
		}
	)
	doc.insert()
	return {"doctype": doc.doctype, "name": doc.name}


@frappe.whitelist(methods=["POST"])
def create_monthly_schedule(company, name, start_date, end_date=None, month_end=0):
	_company(company)
	doc = _read("Purchase Invoice", name, "write", lock=True)
	frappe.has_permission("Purchase Invoice", "create", throw=True)
	frappe.has_permission("Auto Repeat", "create", throw=True)
	if (
		doc.company != company
		or doc.docstatus != 0
		or doc.is_return
		or doc.update_stock
		or doc.bill_no
		or doc.auto_repeat
	):
		frappe.throw(
			_("Use a clean draft expense template without a supplier bill number or existing schedule.")
		)
	for item in doc.items:
		if (
			item.purchase_order
			or item.purchase_receipt
			or item.is_fixed_asset
			or (item.item_code and frappe.get_cached_value("Item", item.item_code, "is_stock_item"))
		):
			frappe.throw(
				_("Monthly expenses cannot repeat stock, assets, purchase orders, or goods receipts.")
			)
	if not isinstance(start_date, str) or not start_date:
		frappe.throw(_("Select a monthly anchor date."))
	begin = getdate(start_date)
	if begin < getdate() or (begin.day > 28 and not cint(month_end)):
		frappe.throw(_("Use an anchor date from today onward, on day 1–28, or select month end."))
	if end_date and getdate(end_date) <= begin:
		frappe.throw(_("The end date must be after the anchor date."))
	if frappe.db.exists(
		"Auto Repeat", {"reference_doctype": "Purchase Invoice", "reference_document": name, "disabled": 0}
	):
		frappe.throw(_("This expense template already has an active schedule."))
	repeat = frappe.get_doc(
		{
			"doctype": "Auto Repeat",
			"reference_doctype": "Purchase Invoice",
			"reference_document": name,
			"frequency": "Monthly",
			"start_date": begin,
			"end_date": end_date or None,
			"repeat_on_day": begin.day,
			"repeat_on_last_day": cint(month_end),
			"submit_on_creation": 0,
			"notify_by_email": 0,
		}
	)
	repeat.insert()
	return {"name": repeat.name, "next_schedule_date": repeat.next_schedule_date}


@frappe.whitelist(methods=["POST"])
def toggle_schedule(company, name, disabled):
	_company(company)
	doc = _read("Auto Repeat", name, "write", lock=True)
	if doc.reference_doctype != "Purchase Invoice" or doc.frequency != "Monthly" or doc.submit_on_creation:
		frappe.throw(_("Manage this schedule in the full form."))
	source = _read("Purchase Invoice", doc.reference_document, "write", lock=True)
	if source.company != company:
		frappe.throw(_("Select a schedule in this company."))
	if not cint(disabled) and frappe.db.exists(
		"Auto Repeat",
		{
			"reference_doctype": "Purchase Invoice",
			"reference_document": source.name,
			"disabled": 0,
			"name": ["!=", doc.name],
		},
	):
		frappe.throw(_("Another active schedule already uses this template. Review it before resuming."))
	doc.disabled = cint(disabled)
	doc.save()
	return {"name": doc.name}


@frappe.whitelist()
def get_receipts(company, doctype, name):
	_company(company)
	if doctype not in (*INVOICES.values(), "Payment Entry"):
		frappe.throw(_("Select an invoice or payment."))
	doc = _read(doctype, name)
	if doc.company != company:
		frappe.throw(_("Select a document in this company."))
	return frappe.get_list(
		"File",
		filters={"attached_to_doctype": doctype, "attached_to_name": name, "is_private": 1, "is_folder": 0},
		fields=["name", "file_name", "file_url"],
		order_by="creation desc",
		limit_page_length=50,
	)


@frappe.whitelist(methods=["POST"])
def attach_receipt(company, doctype, name, filename, content):
	from frappe.utils.file_manager import save_file

	_company(company)
	if doctype not in (*INVOICES.values(), "Payment Entry"):
		frappe.throw(_("Select an invoice or payment."))
	doc = _read(doctype, name, "write")
	frappe.has_permission("File", "create", throw=True)
	if doc.company != company or doc.docstatus == 2:
		frappe.throw(_("Select an active document in this company."))
	if (
		not isinstance(filename, str)
		or len(filename) > 140
		or any(c in filename for c in ("/", "\\", "\x00"))
		or not isinstance(content, str)
		or len(content) > 7_000_000
	):
		frappe.throw(_("Upload a PDF, PNG, or JPEG receipt up to 5 MB."))
	try:
		data = base64.b64decode(content, validate=True)
	except ValueError:
		frappe.throw(_("The receipt data is invalid."))
	if not data or len(data) > 5 * 1024 * 1024:
		frappe.throw(_("Upload a receipt up to 5 MB."))
	valid = (
		(filename.lower().endswith(".pdf") and data.startswith(b"%PDF-"))
		or (filename.lower().endswith(".png") and data.startswith(b"\x89PNG\r\n\x1a\n"))
		or (filename.lower().endswith((".jpg", ".jpeg")) and data.startswith(b"\xff\xd8\xff"))
	)
	if not valid:
		frappe.throw(_("Use a PDF, PNG, or JPEG file matching its extension."))
	file = save_file(filename, data, doctype, name, is_private=1)
	return {"name": file.name, "file_url": file.file_url}

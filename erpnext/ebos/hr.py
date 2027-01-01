# Copyright (c) 2026, ESAFE and contributors
# License: GNU General Public License v3. See license.txt

"""Easy HR adapters. HR records retain their native permissions and approval workflows."""

import base64
import binascii
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP

import frappe
from frappe import _
from frappe.utils import cint, getdate

from erpnext.ebos.accounting import _company, _positive, _read

# Only explicitly supported fields are ever selected; schema differences are detected at runtime.
VIEWS = {
	"jobs": ("Job Opening", "Job openings", ("job_title", "designation", "status", "publish", "closes_on")),
	"applicants": ("Job Applicant", "Applicants & CVs", ("applicant_name", "job_title", "status")),
	"offers": ("Job Offer", "Hiring", ("applicant_name", "job_applicant", "designation", "status")),
	"employees": ("Employee", "Employees", ("employee_name", "department", "designation", "status")),
	"attendance": ("Attendance", "Attendance", ("employee_name", "attendance_date", "status", "shift")),
	"leave": ("Leave Application", "Leave", ("employee_name", "leave_type", "from_date", "to_date", "status")),
	"roster": ("Shift Assignment", "Roster", ("employee_name", "shift_type", "start_date", "end_date", "status")),
	"payroll": ("Salary Slip", "Payroll", ("employee_name", "start_date", "end_date", "currency", "net_pay", "status")),
	"advances": ("Employee Advance", "Advances", ("employee_name", "posting_date", "currency", "advance_amount", "paid_amount", "status")),
	"claims": ("Expense Claim", "Expense claims", ("employee_name", "posting_date", "total_claimed_amount", "total_sanctioned_amount", "status")),
	"commissions": ("Additional Salary", "Commissions & incentives", ("employee_name", "payroll_date", "salary_component", "amount", "type")),
}
PAGE_SIZE = 30


def _available(doctype, permission="read"):
	return bool(frappe.db.exists("DocType", doctype) and frappe.has_permission(doctype, permission))


def _scope(doctype, company):
	meta = frappe.get_meta(doctype)
	if meta.has_field("company"):
		return {"company": company}
	if doctype == "Job Applicant":
		if not _available("Job Opening"):
			return {"name": ["in", []]}
		jobs = frappe.get_list("Job Opening", filters={"company": company}, pluck="name", limit_page_length=0)
		return {"job_title": ["in", jobs]}
	# Never display unscoped records when an unexpected schema is installed.
	frappe.throw(_("This HR module needs a compatible company field before it can be opened here."))


@frappe.whitelist()
def get_overview(company):
	doc = _company(company)
	views = []
	for key, (doctype, label, _) in VIEWS.items():
		installed = bool(frappe.db.exists("DocType", doctype))
		readable = installed and frappe.has_permission(doctype, "read")
		count = None
		if readable:
			filters = _scope(doctype, company)
			if frappe.get_meta(doctype).is_submittable:
				filters["docstatus"] = ["<", 2]
			rows = frappe.get_list(doctype, filters=filters, fields=[{"COUNT": "name", "as": "total"}])
			count = rows[0].total if rows else 0
		views.append({"key": key, "label": label, "doctype": doctype, "installed": installed,
			"readable": bool(readable), "count": count,
			"can_create": bool(readable and frappe.has_permission(doctype, "create"))})
	return {"company": company, "country": doc.country, "currency": doc.default_currency,
		"views": views, "careers_url": "/ebos-careers",
		"payroll_help": "EPF: employee 8%, employer 12%; ETF: employer 3%. Confirm eligible earnings, exemptions and effective dates before payroll. Employer contributions are not deducted from employee pay.",
		"commission_help": "Additional salary records are payroll inputs, not proof of received-payment commission accrual. Automatic allocation-based commission and reversal handling are pending."}


@frappe.whitelist()
def get_table(company, view="employees", search="", start=0):
	_company(company)
	if view not in VIEWS:
		frappe.throw(_("Choose a valid HR view."))
	doctype, label, candidates = VIEWS[view]
	if not _available(doctype):
		frappe.throw(_("This HR module is unavailable or you do not have permission."), frappe.PermissionError)
	filters = _scope(doctype, company)
	meta = frappe.get_meta(doctype)
	if meta.is_submittable:
		filters["docstatus"] = ["<", 2]
	fields = ["name"] + [field for field in candidates if meta.has_field(field)]
	if meta.is_submittable:
		fields.append("docstatus")
	search = str(search or "").strip()[:100]
	or_filters = [[doctype, field, "like", f"%{search}%"] for field in fields if field in ("name", "employee_name", "applicant_name", "job_title")] if search else None
	start = max(0, cint(start))
	rows = frappe.get_list(doctype, fields=fields, filters=filters, or_filters=or_filters,
		order_by="modified desc, name desc", limit_start=start, limit_page_length=PAGE_SIZE + 1)
	return {"doctype": doctype, "label": label, "fields": fields, "rows": rows[:PAGE_SIZE],
		"has_more": len(rows) > PAGE_SIZE, "start": start,
		"can_create": bool(frappe.has_permission(doctype, "create"))}


@frappe.whitelist()
def get_employee_options(company):
	_company(company)
	if not _available("Employee"):
		frappe.throw(_("Employee access is required."), frappe.PermissionError)
	return frappe.get_list("Employee", filters={"company": company, "status": "Active"},
		fields=["name", "employee_name"], order_by="employee_name", limit_page_length=0)


@frappe.whitelist(methods=["POST"])
def prepare_request(company, kind, employee, values):
	company_doc = _company(company)
	if kind not in ("attendance", "leave", "advances", "claims"):
		frappe.throw(_("Choose a supported HR request."))
	doctype = VIEWS[kind][0]
	if not _available(doctype, "create"):
		frappe.throw(_("You cannot create this HR request."), frappe.PermissionError)
	emp = _read("Employee", employee)
	if emp.company != company or emp.status != "Active":
		frappe.throw(_("Select an active employee in this company."))
	values = frappe.parse_json(values) if isinstance(values, str) else values
	if not isinstance(values, dict):
		frappe.throw(_("Enter valid request details."))
	doc = frappe.new_doc(doctype)
	doc.employee, doc.company = employee, company
	if kind == "attendance":
		if values.get("status") not in ("Present", "Absent", "Work From Home"):
			frappe.throw(_("Select Present, Absent or Work From Home. Use leave management for leave."))
		doc.attendance_date, doc.status = getdate(values.get("date")), values["status"]
	elif kind == "leave":
		doc.from_date, doc.to_date = getdate(values.get("from_date")), getdate(values.get("to_date"))
		if doc.to_date < doc.from_date:
			frappe.throw(_("Leave end date must follow the start date."))
		_read("Leave Type", values.get("leave_type"))
		doc.leave_type, doc.description, doc.status = values["leave_type"], _text(values.get("description"), 1000), "Open"
	elif kind == "advances":
		doc.posting_date = getdate(values.get("date"))
		doc.advance_amount = _positive(values.get("amount"))
		doc.currency = company_doc.default_currency
		doc.purpose = _text(values.get("description"), 1000, required=True)
	else:
		_read("Expense Claim Type", values.get("expense_type"))
		doc.posting_date = getdate(values.get("date"))
		doc.append("expenses", {"expense_date": doc.posting_date, "expense_type": values["expense_type"],
			"amount": _positive(values.get("amount")), "description": _text(values.get("description"), 1000, required=True)})
	# Standard validations, employee-level permissions, approvals and mandatory custom fields apply.
	doc.insert()
	return {"doctype": doctype, "name": doc.name, "docstatus": doc.docstatus}


def _text(value, length, required=False):
	if not isinstance(value, str) or len(value.strip()) > length or (required and not value.strip()):
		frappe.throw(_("Enter valid text within the stated length."))
	return value.strip()


@frappe.whitelist()
def get_request_options(company):
	_company(company)
	return {key: frappe.get_list(dt, pluck="name", order_by="name", limit_page_length=0) if _available(dt) else []
		for key, dt in (("leave_types", "Leave Type"), ("expense_types", "Expense Claim Type"))}


def _cv_bytes(filename, content):
	if not isinstance(filename, str) or not filename.lower().endswith(".pdf") or any(c in filename for c in ("/", "\\", "\x00")):
		frappe.throw(_("Upload a PDF CV with a plain filename."))
	if not isinstance(content, str) or len(content) > 7_000_000:
		frappe.throw(_("CV must be a PDF of no more than 5 MiB."))
	try:
		data = base64.b64decode(content, validate=True)
	except (ValueError, binascii.Error):
		frappe.throw(_("The CV upload is invalid."))
	if not data.startswith(b"%PDF-") or len(data) > 5 * 1024 * 1024:
		frappe.throw(_("CV must be a PDF of no more than 5 MiB."))
	return data


@frappe.whitelist(methods=["POST"])
def attach_cv(company, applicant, filename, content):
	_company(company)
	doc = _read("Job Applicant", applicant, permission="write", lock=True)
	job = _read("Job Opening", doc.job_title)
	if job.company != company:
		frappe.throw(_("This applicant belongs to another company."))
	if not frappe.has_permission("File", "create"):
		frappe.throw(_("You cannot upload files."), frappe.PermissionError)
	data = _cv_bytes(filename, content)
	from frappe.utils.file_manager import save_file

	file = save_file(filename, data, "Job Applicant", doc.name, is_private=1, df="resume_attachment")
	doc.resume_attachment = file.file_url
	doc.save()
	return {"name": file.name, "file_url": file.file_url}


def statutory_preview(earnings, epf_base, etf_base, employee_rate=8, employer_rate=12, etf_rate=3, other_deductions=0):
	"""Explicit earnings bases: no assumption that every allowance is statutory earnings."""
	def number(value, maximum=None):
		try:
			n = Decimal(str(value))
		except (InvalidOperation, ValueError):
			frappe.throw(_("Enter valid payroll amounts and rates."))
		if not n.is_finite() or n < 0 or (maximum is not None and n > maximum):
			frappe.throw(_("Payroll amounts must be non-negative and rates between 0 and 100."))
		return n

	gross, epf, etf = map(number, (earnings, epf_base, etf_base))
	employee, employer, fund = [number(n, 100) for n in (employee_rate, employer_rate, etf_rate)]
	deductions = number(other_deductions)
	if epf > gross or etf > gross:
		frappe.throw(_("Eligible earnings bases cannot exceed gross earnings in this preview."))
	def rounded(value):
		return float(value.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))
	employee_epf = (epf * employee / 100).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
	employer_epf = (epf * employer / 100).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
	employer_etf = (etf * fund / 100).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
	return {"gross": rounded(gross), "employee_epf": rounded(employee_epf), "employer_epf": rounded(employer_epf),
		"employer_etf": rounded(employer_etf), "other_deductions": rounded(deductions),
		"net_estimate": rounded(gross - employee_epf - deductions),
		"employer_cost": rounded(gross + employer_epf + employer_etf)}


@frappe.whitelist(methods=["POST"])
def preview_payroll(company, values):
	doc = _company(company)
	if not _available("Salary Slip", "create"):
		frappe.throw(_("Payroll preparation permission is required."), frappe.PermissionError)
	values = frappe.parse_json(values) if isinstance(values, str) else values
	if not isinstance(values, dict) or set(values) - {"earnings", "epf_base", "etf_base", "employee_rate", "employer_rate", "etf_rate", "other_deductions"}:
		frappe.throw(_("Enter valid payroll preview inputs."))
	if not all(key in values for key in ("earnings", "epf_base", "etf_base")):
		frappe.throw(_("Gross earnings and both eligible earnings bases are required."))
	return {"currency": doc.default_currency, "preview_only": True, **statutory_preview(**values)}

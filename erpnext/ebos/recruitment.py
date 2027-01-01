# Copyright (c) 2026, ESAFE and contributors
# License: GNU General Public License v3. See license.txt

"""Opt-in public recruitment with a fixed field allowlist and private CV storage."""

import frappe
from frappe import _
from frappe.rate_limiter import rate_limit
from frappe.utils import cint, getdate, now_datetime, validate_email_address

from erpnext.ebos.hr import _cv_bytes, _text


def _enabled():
	settings = frappe.get_single("Ebos Settings")
	return bool(settings.get("enable_public_recruitment") and settings.get("recruitment_privacy_notice")
		and frappe.db.exists("DocType", "Job Opening") and frappe.db.exists("DocType", "Job Applicant"))


def public_jobs():
	if not _enabled():
		return []
	# Deliberate public projection: only explicitly published, open jobs, never HR records/counts.
	rows = frappe.get_all("Job Opening", filters={"publish": 1, "status": "Open"},
		fields=["name", "job_title", "company", "designation", "closes_on"], order_by="modified desc", limit_page_length=100)
	return [row for row in rows if not row.closes_on or getdate(row.closes_on) >= getdate()]


@frappe.whitelist(allow_guest=True, methods=["POST"])
@rate_limit(limit=5, seconds=3600, methods=["POST"])
def apply(job, applicant_name, email, filename, content, consent=0, website=""):
	if not _enabled():
		frappe.throw(_("Online applications are not enabled."))
	if website or not cint(consent):
		frappe.throw(_("Consent is required to submit your application."))
	if not isinstance(job, str) or not job:
		frappe.throw(_("Choose a job opening."))
	opening = frappe.get_doc("Job Opening", job, for_update=True)
	if not opening.publish or opening.status != "Open" or (opening.closes_on and getdate(opening.closes_on) < getdate()):
		frappe.throw(_("This opening is no longer accepting applications."))
	name = _text(applicant_name, 140, required=True)
	email = _text(email, 140, required=True)
	validate_email_address(email, throw=True)
	data = _cv_bytes(filename, content)
	# Same response for duplicates: never disclose whether another person has applied.
	if not frappe.db.exists("Job Applicant", {"job_title": job, "email_id": email}):
		doc = frappe.get_doc({"doctype": "Job Applicant", "applicant_name": name, "email_id": email,
			"job_title": job, "status": "Open", "cover_letter": f"Online application consent recorded: {now_datetime()}\nPrivacy notice: {frappe.get_single('Ebos Settings').recruitment_privacy_notice}"})
		# Intentional narrow guest privilege: controlled applicant fields for a published opening only.
		doc.insert(ignore_permissions=True)
		from frappe.utils.file_manager import save_file

		file = save_file(filename, data, "Job Applicant", doc.name, is_private=1, df="resume_attachment")
		doc.resume_attachment = file.file_url
		doc.save(ignore_permissions=True)
	return {"message": "Thank you. Your application has been received."}

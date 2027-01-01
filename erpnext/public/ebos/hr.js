// Easy HR uses server-authorized documents; no sample employee or payroll data is synthesized.
export async function mountHR(root, { api, dialog, esc, route, company }) {
	if (!root) return;
	if (!company) { root.innerHTML = '<p class="empty-state">Select a company to open Easy HR.</p>'; return; }
	let overview;
	let view = "employees", start = 0, search = "", ticket = 0;
	const label = (key) => key.replaceAll("_", " ").replace(/^./, (c) => c.toUpperCase());
	const errorText = (error) => error.message || "This action could not be completed.";
	try { overview = await api("hr.get_overview", {company}); }
	catch (error) { root.innerHTML = `<p role="alert">${esc(errorText(error))}</p>`; return; }
	view = overview.views.find((v) => v.key === view && v.readable)?.key || overview.views.find((v) => v.readable)?.key;
	const active = () => overview.views.find((v) => v.key === view);
	root.innerHTML = `<section class="hr-journey" aria-label="People flow">
		<span>1. Attract & hire<small>Website application → CV review → interview → offer</small></span>
		<span>2. Welcome & organise<small>Employee → position → salary setup → roster</small></span>
		<span>3. Track daily work<small>Attendance → leave → advances & claims</small></span>
		<span>4. Review & pay<small>Payroll inputs → approval → salary payment</small></span></section>
		<section class="accounting-sheet"><div class="section-heading"><div><h2>People, with a clear next step.</h2><p>Company records and existing approval rules stay connected.</p></div><a class="button" href="/ebos-careers" target="_blank" rel="noopener">Website recruitment</a></div>
		<div class="accounting-tabs" aria-label="HR views">${overview.views.map((v) => `<button class="button" data-hr-view="${v.key}" ${v.readable ? "" : "disabled"} aria-pressed="${v.key === view}" title="${esc(v.readable ? v.label : v.installed ? "Access required" : "Module needs enabling")}">${esc(v.label)}${v.count === null ? "" : ` · ${v.count}`}</button>`).join("")}</div>
		${overview.views.some((v) => !v.installed) ? '<p class="hr-note">Some people modules need enabling by your administrator. Existing HR records remain in their owning app.</p>' : ""}
		<form class="accounting-filters" id="hr-search"><label class="accounting-search">Search this view<input name="search" type="search" maxlength="100" placeholder="Employee, applicant or reference"></label><button class="button">Search</button></form>
		<div class="accounting-toolbar"><p id="hr-view-label"></p><div id="hr-actions"></div></div>
		<div id="hr-content" aria-live="polite"></div><div class="accounting-toolbar"><button class="button" id="hr-prev">Previous</button><span id="hr-page"></span><button class="button" id="hr-next">Next</button></div>
		<p class="hr-note">Only records you can read are counted. Drafts require review in the full form before approval or posting. Amounts in separate currencies are never combined.</p></section>`;
	const content = root.querySelector("#hr-content");
	async function load() {
		const current = ++ticket;
		if (!view) { content.innerHTML = '<p>No HR modules are available to your account. Ask your administrator to enable the people modules and assign access.</p>'; root.querySelector("#hr-prev").disabled = root.querySelector("#hr-next").disabled = true; return; }
		root.querySelectorAll("[data-hr-view]").forEach((b) => b.setAttribute("aria-pressed", b.dataset.hrView === view));
		content.innerHTML = '<p role="status">Loading HR records…</p>';
		root.querySelector("#hr-view-label").textContent = active().label;
		root.querySelector("#hr-actions").innerHTML = `<a class="button" href="${route(active().doctype)}">Full workspace</a> ${active().can_create && ["attendance", "leave", "advances", "claims"].includes(view) ? '<button class="button primary" data-request>New request</button>' : ""} ${active().can_create && view === "payroll" ? '<button class="button" data-payroll>EPF / ETF preview</button>' : ""} <button class="button" data-guide aria-label="Help for this HR process">?</button>`;
		try {
			const result = await api("hr.get_table", {company, view, search, start});
			if (current !== ticket || !root.isConnected) return;
			content.innerHTML = result.rows.length ? `<div class="accounting-grid" role="region" tabindex="0" aria-label="${esc(result.label)} table"><table class="accounting-table"><thead><tr>${result.fields.map((f) => `<th scope="col">${esc(label(f))}</th>`).join("")}<th scope="col">Next action</th></tr></thead><tbody>${result.rows.map((row) => `<tr>${result.fields.map((f) => `<td>${esc(row[f] ?? "—")}</td>`).join("")}<td><a class="button" href="${route(result.doctype, row.name)}">Review</a>${view === "applicants" ? ` <button class="button" data-cv="${esc(row.name)}">Upload CV</button>` : ""}</td></tr>`).join("")}</tbody></table></div>` : '<p class="empty-state">No matching records. Open the full workspace to create or review records.</p>';
			root.querySelector("#hr-prev").disabled = start === 0;
			root.querySelector("#hr-next").disabled = !result.has_more;
			root.querySelector("#hr-page").textContent = `Page ${Math.floor(start / 30) + 1} · up to 30 records`;
		} catch (error) { if (current === ticket) content.innerHTML = `<p role="alert">${esc(errorText(error))}</p>`; }
	}
	root.querySelector("#hr-search").addEventListener("submit", (event) => {event.preventDefault(); search = new FormData(event.target).get("search"); start = 0; load();});
	root.querySelector("#hr-prev").addEventListener("click", () => { start = Math.max(0, start - 30); load(); });
	root.querySelector("#hr-next").addEventListener("click", () => { start += 30; load(); });
	root.addEventListener("click", async (event) => {
		const button = event.target.closest("button");
		if (!button) return;
		if (button.dataset.hrView) {view = button.dataset.hrView; start = 0; load();}
		if (button.hasAttribute("data-guide")) {
			const guidance = {jobs: "Create a job opening with its company, position, closing date and description. Publish only after review. Online recruitment must be enabled in Business setup with your privacy notice.", applicants: "Review the privately stored CV in the applicant form. Shortlist candidates, arrange interviews, then prepare an offer. Applicants are scoped through job openings you can read.", offers: "Review the offer, compensation and approval status in the full form. Complete acceptance and employee onboarding using the existing hiring actions.", employees: "Maintain employee records, positions, responsibilities, documents and reporting lines. Set up salary structure assignments before payroll.", attendance: "Prepare attendance drafts. Existing shift, duplicate attendance and leave validations apply. Review and submit in the full form.", leave: "Leave requests use existing leave types, allocations and approvers. Review available balances and dates before submission.", roster: "Manage shifts and assignments in the full workspace. Attendance follows the assigned shift and existing rules.", payroll: overview.payroll_help + " This preview does not create salary components, calculate taxes or post payroll. Configure salary structures, assignments and employer liabilities in the full workspace.", advances: "Employee advances are expense advances in company currency. A draft does not pay money. Review accounts, approvals and repayment settings before submission. Salary advances may require separate payroll configuration.", claims: "Enter the actual expense, category and date. Existing accounting and approver configuration applies. Attach receipts and review in the full form.", commissions: overview.commission_help};
			dialog(`${active().label} help`, `<p class="hr-note">${esc(guidance[view])}</p>`);
		}
		if (button.hasAttribute("data-request")) await request();
		if (button.hasAttribute("data-payroll")) payroll();
		if (button.dataset.cv) cv(button.dataset.cv);
	});
	const input = (name, title, type = "text", attrs = "") => `<label>${title}<input name="${name}" type="${type}" ${attrs} required></label>`;
	const select = (name, title, options) => `<label>${title}<select name="${name}" required><option value="">Select…</option>${options.map((o) => `<option value="${esc(o.value ?? o)}">${esc(o.label ?? o)}</option>`).join("")}</select></label>`;
	function bindForm(el, handler) {
		el.querySelector("form").addEventListener("submit", async (event) => {
			event.preventDefault();
			const button = event.target.querySelector('[type="submit"]');
			const status = el.querySelector('[role="status"]');
			button.disabled = true; status.textContent = "Preparing…";
			try { await handler(Object.fromEntries(new FormData(event.target)), status); }
			catch (error) { status.textContent = errorText(error); }
			finally {button.disabled = false;}
		});
	}
	async function request() {
		const kind = view;
		const el = dialog(`New ${active().label.toLowerCase()} request`, '<p role="status">Loading request options…</p>');
		try {
			const [employees, options] = await Promise.all([api("hr.get_employee_options", {company}), api("hr.get_request_options", {company})]);
			if (!el.isConnected) return;
			const fields = kind === "attendance" ? input("date", "Attendance date", "date") + select("status", "Status", ["Present", "Absent", "Work From Home"]) : kind === "leave" ? select("leave_type", "Leave type", options.leave_types) + input("from_date", "From", "date") + input("to_date", "To", "date") + input("description", "Reason", "text", 'maxlength="1000"') : input("date", "Expense / posting date", "date") + input("amount", `Amount · ${esc(overview.currency)}`, "number", 'min="0.01" step="0.01"') + (kind === "claims" ? select("expense_type", "Expense category", options.expense_types) : "") + input("description", "Purpose", "text", 'maxlength="1000"');
			el.querySelector('[role="status"]').outerHTML = `<form class="accounting-form">${select("employee", "Employee", employees.map((e) => ({value: e.name, label: `${e.employee_name} · ${e.name}`})))}${fields}<p>Prepares a draft. Existing approvals and mandatory fields apply.</p><button class="button primary" type="submit">Prepare draft</button><p role="status" aria-live="polite"></p></form>`;
			bindForm(el, async ({employee, ...values}, status) => {
				const result = await api("hr.prepare_request", {company, kind, employee, values}, true);
				status.innerHTML = `Draft prepared. <a href="${route(result.doctype, result.name)}">Review and complete ${esc(result.name)}</a>`;
				el.querySelector('[type="submit"]').hidden = true;
				load();
			});
		} catch (error) {el.querySelector('[role="status"]').textContent = errorText(error);}
	}
	function payroll() {
		const fields = [["earnings", "Gross earnings", ""], ["epf_base", "EPF eligible earnings", ""], ["etf_base", "ETF eligible earnings", ""], ["employee_rate", "Employee EPF %", "8"], ["employer_rate", "Employer EPF %", "12"], ["etf_rate", "Employer ETF %", "3"], ["other_deductions", "Other deductions (including separately calculated taxes)", "0"]];
		const el = dialog("Sri Lankan payroll preview", `<form class="accounting-form"><p>${esc(overview.payroll_help)}</p>${fields.map(([key, title, value]) => input(key, title, "number", `min="0" step="0.01" ${key.includes("rate") ? 'max="100"' : ""} value="${value}"`)).join("")}<p>Preview only in ${esc(overview.currency)}. Enter eligible earnings explicitly. Taxes, exemptions, overtime, attendance proration and salary posting require the full payroll setup.</p><button class="button primary" type="submit">Calculate preview</button><p role="status" aria-live="polite"></p></form>`);
		bindForm(el, async (values, status) => {const result = await api("hr.preview_payroll", {company, values}, true); status.innerHTML = `<span class="hr-preview">${["gross", "employee_epf", "employer_epf", "employer_etf", "net_estimate", "employer_cost"].map((key) => `<span>${esc(label(key))}<strong>${esc(result.currency)} ${Number(result[key]).toLocaleString(undefined, {minimumFractionDigits: 2, maximumFractionDigits: 2})}</strong></span>`).join("")}</span>`;});
	}
	function cv(applicant) {
		const el = dialog("Upload private CV", '<form class="accounting-form"><label>CV · PDF, maximum 5 MiB<input name="cv" type="file" accept=".pdf,application/pdf" required></label><p>Replaces the current CV link; earlier file attachments remain in the applicant record.</p><button class="button primary" type="submit">Upload CV</button><p role="status" aria-live="polite"></p></form>');
		bindForm(el, async ({cv: file}, status) => {
			if (file.size > 5 * 1024 * 1024) throw new Error("CV must be no more than 5 MiB.");
			const content = await new Promise((resolve, reject) => {const reader = new FileReader(); reader.onload = () => resolve(String(reader.result).split(",")[1]); reader.onerror = () => reject(new Error("Could not read this CV.")); reader.readAsDataURL(file);});
			await api("hr.attach_cv", {company, applicant, filename: file.name, content}, true);
			status.textContent = "Private CV uploaded. Open the applicant record to review it.";
		});
	}
	await load();
}

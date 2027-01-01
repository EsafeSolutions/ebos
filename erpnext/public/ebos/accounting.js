// ebos accounting tables. Amounts and ledger records always come from the server.
const views = {
	bills: {
		label: "Supplier bills",
		columns: [
			["name", "Bill"],
			["supplier", "Supplier"],
			["posting_date", "Date"],
			["due_date", "Due"],
			["currency", "Bill currency"],
			["grand_total", "Total", "number"],
			["party_account_currency", "Balance currency"],
			["outstanding_amount", "Outstanding", "number"],
			["status", "Status"],
			["bill_no", "Supplier reference"],
		],
	},
	receivables: {
		label: "Customer invoices",
		columns: [
			["name", "Invoice"],
			["customer", "Customer"],
			["posting_date", "Date"],
			["due_date", "Due"],
			["currency", "Invoice currency"],
			["grand_total", "Total", "number"],
			["party_account_currency", "Balance currency"],
			["outstanding_amount", "Outstanding", "number"],
			["status", "Status"],
		],
	},
	payments: {
		label: "Payments & receipts",
		columns: [
			["name", "Payment"],
			["posting_date", "Date"],
			["payment_type", "Direction"],
			["party", "Party"],
			["paid_from", "From account"],
			["paid_from_account_currency", "From currency"],
			["paid_amount", "Paid", "number"],
			["paid_to", "To account"],
			["paid_to_account_currency", "To currency"],
			["received_amount", "Received", "number"],
			["reference_no", "Reference"],
			["status", "Status"],
		],
	},
	banks: {
		label: "Bank management",
		columns: [
			["account_name", "Account label"],
			["bank", "Bank"],
			["number_mask", "Account number"],
			["account", "Ledger"],
			["currency", "Currency"],
			["balance", "Ledger balance today", "number"],
			["is_default", "Default", "yesno"],
			["disabled", "Disabled", "yesno"],
		],
	},
	recurring: {
		label: "Monthly expenses",
		columns: [
			["name", "Schedule"],
			["reference_document", "Expense template"],
			["start_date", "Anchor date"],
			["next_schedule_date", "Next draft"],
			["end_date", "End date"],
			["status", "Status"],
			["submit_on_creation", "Auto-submit", "yesno"],
		],
	},
	cashflow: {
		label: "Cash flow",
		columns: [
			["posting_date", "Date"],
			["account", "Bank / cash ledger"],
			["currency", "Currency"],
			["opening", "Opening", "number"],
			["inflow", "Money in", "number"],
			["outflow", "Money out", "number"],
			["adjustment", "Opening adjustment", "number"],
			["closing", "Closing", "number"],
		],
	},
};
let saved = null;

export function csvCell(value) {
	if (typeof value === "number") return String(value);
	let text = String(value ?? "");
	if (/^[\s\x00-\x1f]*[=+\-@]/.test(text) || /^[\t\r\n]/.test(text)) text = `'${text}`;
	return `"${text.replaceAll('"', '""')}"`;
}

export async function mountAccounting(host, helpers) {
	const { api, dialog, esc, route, company } = helpers;
	if (!host || !company) {
		if (host) host.innerHTML = "<p>Select a company to open Easy Accounting.</p>";
		return;
	}
	const today = new Date();
	const iso = (d) =>
		`${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`;
	if (!saved || saved.company !== company)
		saved = {
			company,
			view: "bills",
			from: iso(new Date(today.getFullYear(), today.getMonth(), 1)),
			to: iso(today),
			search: "",
			sort: "",
			direction: "desc",
			offset: 0,
		};
	const state = saved;
	let options = null,
		data = null,
		version = 0;
	const number = (value) =>
		value == null ? "—" : Number(value).toLocaleString(undefined, { maximumFractionDigits: 4 });
	host.innerHTML = `<section class="accounting-sheet"><div class="section-heading"><div><h2 class="sr-only">Accounting tables</h2><p>Bills, money and monthly costs. One clear view.</p></div><button class="button" data-help-accounting aria-label="About accounting tables">?</button></div><nav class="accounting-tabs" aria-label="Accounting tables">${Object.entries(
		views
	)
		.map(
			([key, v]) =>
				`<button class="button" data-view="${key}" aria-pressed="${key === state.view}">${v.label}</button>`
		)
		.join(
			""
		)}</nav><form class="accounting-filters"><label>From<input name="from" type="date" value="${state.from}" required></label><label>To<input name="to" type="date" value="${state.to}" required></label><label class="accounting-search">Search<input name="search" type="search" maxlength="120" value="${esc(state.search)}" placeholder="Name, party or reference"></label><button class="button primary" type="submit">Apply filters</button></form><div class="accounting-toolbar"></div><div class="accounting-data" aria-live="polite"></div></section>`;
	const content = host.querySelector(".accounting-data");
	const toolbar = host.querySelector(".accounting-toolbar");
	const feedback = (el, error) => {
		const target = el.querySelector('[role="status"]');
		if (target) target.textContent = error;
	};
	function link(doctype, name, label = name) {
		return `<a class="text-link" href="${route(doctype, name)}">${esc(label)}</a>`;
	}
	function showHelp() {
		dialog(
			"About Easy Accounting",
			'<p class="dialog-intro">Tables show records your role can access in this company. Sort a column, search, page through records, or export the rows on screen. Draft actions require review and submission in the full form.</p><p>Invoice totals and outstanding balances can use different currencies. Cash flow is posted bank/cash ledger movement, including internal transfers. It is not a bank feed, reconciliation, or a forecast. Receipt attachments do not prove settlement.</p><p>Monthly schedules create draft bills from an expense template. Keep the template as a draft, review generated bills, and confirm the scheduler is running.</p>'
		);
	}
	host.querySelector("[data-help-accounting]").onclick = showHelp;
	function form(title, fields, onSave, buttonText = "Save") {
		const el = dialog(
			title,
			`<form class="accounting-form">${fields}<p role="status" class="form-error" aria-live="polite"></p><div class="dialog-actions"><button class="button primary" type="submit">${buttonText}</button></div></form>`
		);
		el.querySelector("form").onsubmit = async (event) => {
			event.preventDefault();
			const button = el.querySelector('[type="submit"]');
			button.disabled = true;
			try {
				await onSave(Object.fromEntries(new FormData(event.target)), el);
			} catch (error) {
				feedback(el, error.message);
			} finally {
				if (el.open) button.disabled = false;
			}
		};
		return el;
	}
	const field = (label, name, type = "text", attrs = "") =>
		`<label>${label}<input name="${name}" type="${type}" ${attrs}></label>`;
	const select = (label, name, rows, valueKey = "name", textKey = "name") =>
		`<label>${label}<select name="${name}" required><option value="">Choose…</option>${rows.map((r) => `<option value="${esc(typeof r === "string" ? r : r[valueKey])}">${esc(typeof r === "string" ? r : r[textKey])}</option>`).join("")}</select></label>`;
	async function payment(row) {
		form(
			state.view === "bills" ? "Record supplier payment" : "Record customer receipt",
			`<p>Invoice: ${esc(row.name)} · Outstanding ${esc(row.party_account_currency)} ${number(row.outstanding_amount)}. This saves a draft; it does not transfer funds.</p>${select("Bank / cash ledger", "account", options.accounts)}${field(`Amount (${esc(row.party_account_currency)})`, "amount", "number", `min="0.000001" step="any" max="${esc(row.outstanding_amount)}" value="${esc(row.outstanding_amount)}" required`)}${field("Payment reference", "reference_no", "text", 'maxlength="140" required')}${field("Payment date", "reference_date", "date", `value="${iso(today)}" required`)}`,
			async (values, el) => {
				const result = await api(
					"accounting.prepare_payment",
					{ ...values, company, doctype: data.doctype, name: row.name },
					true
				);
				el.querySelector("form").innerHTML =
					`<p>Payment draft ready. ${link(result.doctype, result.name, "Review and submit")}</p>`;
				await load();
			},
			"Prepare draft"
		);
	}
	async function receipts(row) {
		const doctype = data.doctype;
		const el = dialog(
			`Transfer receipts · ${row.name}`,
			`<p>Private attachments only. A receipt file does not change payment status or clear a balance.</p><div class="receipt-list" role="status">Loading attachments…</div><form class="accounting-form"><label>PDF, PNG or JPEG (up to 5 MB)<input name="receipt" type="file" accept=".pdf,.png,.jpg,.jpeg" required></label><p role="status" class="form-error"></p><button class="button primary" type="submit">Attach privately</button></form>`
		);
		async function list() {
			const files = await api("accounting.get_receipts", { company, doctype, name: row.name });
			if (!el.open) return;
			el.querySelector(".receipt-list").innerHTML = files.length
				? `<ul>${files.map((f) => `<li><a href="${esc(f.file_url.startsWith("/private/files/") ? f.file_url : "#")}" target="_blank" rel="noopener">${esc(f.file_name)}</a></li>`).join("")}</ul>`
				: "<p>No private attachments yet.</p>";
		}
		try {
			await list();
		} catch (error) {
			el.querySelector(".receipt-list").textContent = error.message;
		}
		if (!options.can_file) {
			el.querySelector("form").remove();
			return;
		}
		el.querySelector("form").onsubmit = async (event) => {
			event.preventDefault();
			const file = event.target.elements.receipt.files[0];
			const button = event.target.querySelector("button");
			if (!file || file.size > 5 * 1024 * 1024) {
				event.target.querySelector('[role="status"]').textContent = "Choose a receipt up to 5 MB.";
				return;
			}
			button.disabled = true;
			try {
				const encoded = await new Promise((resolve, reject) => {
					const reader = new FileReader();
					reader.onload = () => resolve(String(reader.result).split(",")[1]);
					reader.onerror = () => reject(new Error("The receipt file could not be read."));
					reader.readAsDataURL(file);
				});
				await api(
					"accounting.attach_receipt",
					{ company, doctype, name: row.name, filename: file.name, content: encoded },
					true
				);
				await list();
				event.target.reset();
				event.target.querySelector('[role="status"]').textContent = "Private receipt attached.";
			} catch (error) {
				event.target.querySelector('[role="status"]').textContent = error.message;
			} finally {
				button.disabled = false;
			}
		};
	}
	function schedule(row) {
		form(
			"Repeat a monthly expense",
			`<p>Template: ${esc(row.name)}. Use a clean, non-stock draft without a supplier bill number. Keep this template as a draft.</p>${field("Monthly anchor date", "start_date", "date", `value="${iso(today)}" min="${iso(today)}" required`)}${field("End date (optional)", "end_date", "date")}<label class="accounting-checkbox"><input type="checkbox" name="month_end" value="1"> Repeat at month end</label><p>The next draft date is calculated by the scheduler and shown after saving. Recurring bills are never submitted automatically here.</p>`,
			async (values, el) => {
				const result = await api(
					"accounting.create_monthly_schedule",
					{ ...values, company, name: row.name },
					true
				);
				el.querySelector("form").innerHTML =
					`<p>Schedule ready. Next draft: ${esc(result.next_schedule_date)}. ${link("Auto Repeat", result.name, "Review schedule")}</p>`;
				await load();
			},
			"Create monthly schedule"
		);
	}
	function newTemplate() {
		const el = form(
			"New monthly expense template",
			`${field("Supplier (exact name)", "supplier", "text", "required")}${field("Expense name", "description", "text", 'maxlength="140" placeholder="Rent, internet, utilities…" required')}${select("Expense ledger", "expense_account", options.expenses)}${select("Currency", "currency", options.currencies)}${field("Amount before taxes", "amount", "number", 'min="0.000001" step="any" required')}${field(`Exchange rate to ${esc(options.currency)}`, "conversion_rate", "number", 'min="0.000001" step="any" value="1" required')}<p>Use 1 for the company currency. For another currency, enter the applicable rate. Review taxes and cost centres in the saved draft.</p>`,
			async (values, el) => {
				const result = await api("accounting.create_expense_template", { ...values, company }, true);
				el.querySelector("form").innerHTML =
					`<p>Expense template saved. ${link(result.doctype, result.name, "Review template")}</p><button class="button primary" type="button" data-repeat-new>Set monthly schedule</button>`;
				el.querySelector("[data-repeat-new]").onclick = () => schedule({ name: result.name });
				await load();
			},
			"Save draft template"
		);
		const currency = el.querySelector('[name="currency"]');
		const rate = el.querySelector('[name="conversion_rate"]');
		currency.value = options.currency;
		const updateRate = () => {
			rate.readOnly = currency.value === options.currency;
			rate.value = rate.readOnly ? "1" : "";
		};
		currency.onchange = updateRate;
		updateRate();
	}
	function newBank() {
		form(
			"Add a bank",
			field("Bank name", "bank_name", "text", 'maxlength="140" required'),
			async (values, el) => {
				await api("accounting.create_bank", { ...values, company }, true);
				options = await api("accounting.get_options", { company });
				el.close();
				await load();
			}
		);
	}
	function newBankAccount() {
		form(
			"Add company bank account",
			`${select("Bank", "bank", options.banks)}${select(
				"Existing bank ledger",
				"account",
				options.accounts.filter((a) => a.account_type === "Bank")
			)}${field("Account label", "account_name", "text", 'maxlength="140" required')}${field("Bank account number", "bank_account_no", "text", 'maxlength="100"')}<p>Country context: ${esc(options.country)}. Currency follows the chosen ledger. Create additional bank/cash ledgers in the full chart of accounts.</p>`,
			async (values, el) => {
				const result = await api("accounting.create_bank_account", { ...values, company }, true);
				el.querySelector("form").innerHTML =
					`<p>Bank account ready. ${link("Bank Account", result.name, "Review details")}</p>`;
				await load();
			}
		);
	}
	function rowActions(row, index) {
		let html = "";
		const action = (label, key) =>
			`<button class="sheet-action" data-row="${index}" data-row-action="${key}">${label}</button>`;
		if (["bills", "receivables"].includes(state.view)) {
			if (
				options.can_payment &&
				row.docstatus === 1 &&
				!row.is_return &&
				Number(row.outstanding_amount) > 0
			)
				html += action(state.view === "bills" ? "Record payment" : "Record receipt", "payment");
			html += action("Receipts", "receipts");
			if (state.view === "bills" && row.docstatus === 0 && options.can_repeat)
				html += action("Repeat monthly", "schedule");
		}
		if (state.view === "payments")
			html +=
				action("Receipts", "receipts") +
				(row.docstatus === 0 && options.can_payment_write ? action("Edit note", "note") : "");
		if (state.view === "recurring" && options.can_repeat_write && !row.submit_on_creation)
			html += action(row.disabled ? "Resume" : "Pause", "toggle");
		if (state.view === "banks" && options.can_bank_manage && !row.disabled)
			html += action("Make default", "default");
		return html;
	}
	function draw() {
		const config = views[state.view];
		host.querySelectorAll('[name="from"], [name="to"]').forEach((input) => {
			input.disabled = ["banks", "recurring"].includes(state.view);
		});
		host.querySelector('[name="search"]').disabled = ["banks", "cashflow"].includes(state.view);
		host.querySelectorAll("[data-view]").forEach((b) =>
			b.setAttribute("aria-pressed", String(b.dataset.view === state.view))
		);
		toolbar.innerHTML = `<span>${esc(config.label)} · ${esc(company)}</span><div><button class="button" data-export ${data.rows.length ? "" : "disabled"}>Export shown rows</button>${options.can_template ? '<button class="button" data-template>New expense template</button>' : ""}${state.view === "banks" && options.can_bank ? '<button class="button" data-bank-account>Add bank account</button>' : ""}${state.view === "banks" && options.can_bank_name ? '<button class="button" data-bank>Add bank</button>' : ""}<button class="button" data-reload>Refresh</button></div>`;
		const summaries = data.summary || [];
		content.innerHTML = `${
			state.view === "cashflow"
				? `<p class="sheet-explainer">Posted movements in permitted asset bank/cash ledgers, including internal transfers. Default finance book plus unassigned entries only. Opening adjustments are separate. Amounts stay in each account currency.</p>${
						summaries.length
							? `<div class="cashflow-summary">${summaries
									.map(
										(s) =>
											`<section><h3>${esc(s.currency)}</h3><dl>${[
												["opening", "Opening"],
												["inflow", "In"],
												["outflow", "Out"],
												["adjustment", "Adjustments"],
												["closing", "Closing"],
											]
												.map(
													([k, label]) =>
														`<div><dt>${label}</dt><dd>${number(s[k])}</dd></div>`
												)
												.join("")}</dl></section>`
									)
									.join("")}</div>`
							: ""
					}`
				: '<p class="sheet-explainer">Review drafts before submitting. Invoice totals and outstanding balances may use different currencies. Receipts do not prove settlement.</p>'
		}<div class="sheet-scroll" role="region" aria-label="${esc(config.label)} table" tabindex="0"><table class="finance-table"><caption class="sr-only">${esc(config.label)} in ${esc(company)}. Rows ${state.offset + 1} to ${state.offset + data.rows.length}.</caption><thead><tr><th scope="col">#</th>${config.columns.map(([key, label]) => `<th scope="col" ${state.sort === key ? `aria-sort="${state.direction === "asc" ? "ascending" : "descending"}"` : ""}>${["cashflow", "banks"].includes(state.view) ? esc(label) : `<button data-sort="${key}">${esc(label)}${state.sort === key ? (state.direction === "asc" ? " ↑" : " ↓") : ""}</button>`}</th>`).join("")}<th scope="col">Actions</th></tr></thead><tbody>${data.rows.map((row, index) => `<tr><th scope="row">${state.offset + index + 1}</th>${config.columns.map(([key, label, type]) => `<td class="${type === "number" ? "numeric" : ""}">${(key === "name" || (state.view === "banks" && key === "account_name")) && data.doctype ? link(data.doctype, row.name, row[key]) : key === "reference_document" ? link("Purchase Invoice", row[key]) : type === "number" ? number(row[key]) : type === "yesno" ? (row[key] ? "Yes" : "No") : esc(row[key] ?? "—")}</td>`).join("")}<td class="sheet-actions">${rowActions(row, index)}</td></tr>`).join("")}</tbody></table></div>${data.rows.length ? "" : '<p class="sheet-empty">No permitted records match these filters.</p>'}<div class="sheet-pagination"><span>${data.rows.length} rows shown · ${state.view === "cashflow" ? "summary covers the full date range" : "invoice totals use shown rows"}</span><button class="button" data-page="previous" ${state.offset === 0 ? "disabled" : ""}>Previous</button><button class="button" data-page="next" ${data.has_more ? "" : "disabled"}>Next</button></div><div class="sheet-totals"></div>`;
		if (["bills", "receivables"].includes(state.view)) {
			const sums = {};
			for (const row of data.rows) {
				if (row.docstatus !== 1 || row.is_return) continue;
				const c = row.party_account_currency;
				sums[c] ??= 0;
				sums[c] += Number(row.outstanding_amount || 0);
			}
			content.querySelector(".sheet-totals").textContent = Object.entries(sums)
				.map(([c, n]) => `${c} ${number(n)} outstanding (shown submitted non-return rows)`)
				.join(" · ");
		}
		toolbar.querySelector("[data-reload]").onclick = load;
		toolbar.querySelector("[data-template]")?.addEventListener("click", newTemplate);
		toolbar.querySelector("[data-bank]")?.addEventListener("click", newBank);
		toolbar.querySelector("[data-bank-account]")?.addEventListener("click", newBankAccount);
		toolbar.querySelector("[data-export]").onclick = () => {
			const columns = config.columns;
			const csv =
				"\uFEFF" +
				[
					columns.map((c) => csvCell(c[1])).join(","),
					...data.rows.map((r) => columns.map((c) => csvCell(r[c[0]])).join(",")),
				].join("\r\n");
			const url = URL.createObjectURL(new Blob([csv], { type: "text/csv;charset=utf-8" }));
			const a = document.createElement("a");
			a.href = url;
			a.download = `ebos-${state.view}.csv`;
			a.click();
			setTimeout(() => URL.revokeObjectURL(url), 1000);
		};
		content.querySelectorAll("[data-page]").forEach(
			(b) =>
				(b.onclick = () => {
					state.offset = Math.max(0, state.offset + (b.dataset.page === "next" ? 40 : -40));
					load();
				})
		);
		content.querySelectorAll("[data-sort]").forEach(
			(b) =>
				(b.onclick = () => {
					state.direction =
						state.sort === b.dataset.sort && state.direction === "asc" ? "desc" : "asc";
					state.sort = b.dataset.sort;
					state.offset = 0;
					load();
				})
		);
		content.querySelectorAll("[data-row-action]").forEach(
			(b) =>
				(b.onclick = async () => {
					const row = data.rows[Number(b.dataset.row)];
					if (b.dataset.rowAction === "payment") return payment(row);
					if (b.dataset.rowAction === "receipts") return receipts(row);
					if (b.dataset.rowAction === "schedule") return schedule(row);
					if (b.dataset.rowAction === "note")
						return form(
							`Draft note · ${row.name}`,
							`<label>Note<textarea name="note" maxlength="500" rows="4">${esc(row.remarks || "")}</textarea></label>`,
							async (values, el) => {
								await api(
									"accounting.save_payment_note",
									{ ...values, company, name: row.name, modified: row.modified },
									true
								);
								el.close();
								await load();
							}
						);
					b.disabled = true;
					try {
						if (b.dataset.rowAction === "toggle")
							await api(
								"accounting.toggle_schedule",
								{ company, name: row.name, disabled: row.disabled ? 0 : 1 },
								true
							);
						if (b.dataset.rowAction === "default")
							await api("accounting.set_default_bank", { company, name: row.name }, true);
						await load();
					} catch (error) {
						dialog("Review this action", `<p role="alert">${esc(error.message)}</p>`);
						b.disabled = false;
					}
				})
		);
	}
	async function load() {
		const request = ++version;
		content.innerHTML = '<p role="status">Loading accounting records…</p>';
		try {
			if (!options) options = await api("accounting.get_options", { company });
			if (options.views && !options.views.includes(state.view)) state.view = options.views[0];
			if (!state.view) throw new Error("Your role has no available accounting tables.");
			host.querySelectorAll("[data-view]").forEach((b) => {
				b.disabled = options.views ? !options.views.includes(b.dataset.view) : false;
			});
			const result = await api("accounting.get_table", {
				company,
				view: state.view,
				start_date: state.from,
				end_date: state.to,
				search: state.search,
				start: state.offset,
				sort: state.sort,
				direction: state.direction,
			});
			if (!host.isConnected || request !== version) return;
			data = result;
			draw();
		} catch (error) {
			if (host.isConnected && request === version)
				content.innerHTML = `<p role="alert">${esc(error.message)}</p><button class="button" data-retry>Try again</button>`;
			content.querySelector("[data-retry]")?.addEventListener("click", load);
		}
	}
	host.querySelector(".accounting-filters").onsubmit = (event) => {
		event.preventDefault();
		const values = new FormData(event.target);
		Object.assign(state, {
			from: values.get("from") || state.from,
			to: values.get("to") || state.to,
			search: values.get("search") || "",
			offset: 0,
		});
		load();
	};
	host.querySelectorAll("[data-view]").forEach(
		(b) =>
			(b.onclick = () => {
				state.view = b.dataset.view;
				state.sort = "";
				state.offset = 0;
				load();
			})
	);
	await load();
}

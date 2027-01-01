const { mountAccounting } = await import(
	new URL(`./accounting.js${new URL(import.meta.url).search}`, import.meta.url)
);

const bootElement = document.querySelector("#ebos-boot");
let boot = {};
try {
	boot = JSON.parse(bootElement?.textContent || "{}");
} catch {
	// A static preview has no server boot; it must never invent business data.
}

const root = document.querySelector("#ebos-root");
const state = {
	mode: "flow",
	theme: "colorful",
	profile: "Trading",
	section: "overview",
	tab: "sales",
	data: null,
	loading: true,
	error: "",
	saving: false,
	search: "",
};
const icons = {
	home: '<path d="m3 10 9-7 9 7v10H3z"/><path d="M9 20v-7h6v7"/>',
	tag: '<path d="M20 12 12 20 3 11V3h8z"/><circle cx="7.5" cy="7.5" r=".8"/>',
	cart: '<path d="M2 3h3l3 12h11l3-9H6"/><circle cx="9" cy="20" r="1"/><circle cx="19" cy="20" r="1"/>',
	box: '<path d="m12 2 10 5v10l-10 5-10-5V7zM2 7l10 5 10-5M12 12v10M7 4.5l10 5"/>',
	truck: '<path d="M2 5h12v12H2zM14 10h5l3 4v3h-8"/><circle cx="6" cy="18" r="2"/><circle cx="18" cy="18" r="2"/>',
	calculator:
		'<rect x="5" y="2" width="14" height="20" rx="2"/><path d="M8 6h8M8 10h1m3 0h1m3 0h.1M8 14h1m3 0h1m3 0h.1M8 18h1m3 0h1m3 0h.1"/>',
	users: '<circle cx="9" cy="7" r="3"/><path d="M2 21v-3a7 7 0 0 1 14 0v3M17 4a3 3 0 0 1 0 6m2 5a6 6 0 0 1 3 6"/>',
	check: '<rect x="3" y="3" width="18" height="18" rx="2"/><path d="m7 12 3 3 7-7"/>',
	settings:
		'<path d="m9 3 1-1h4l1 4 4 1 3 3-3 3v4l-4 1-1 4h-4l-1-4-4-1-3-3 3-3V7l4-1z"/><circle cx="12" cy="12" r="3"/>',
	arrow: '<path d="M4 12h16m-6-6 6 6-6 6"/>',
	refresh: '<path d="M20 8a9 9 0 1 0 1 8M20 2v6h-6"/>',
	plus: '<path d="M12 5v14M5 12h14"/>',
	menu: '<path d="M3 6h18M3 12h18M3 18h18"/>',
	search: '<circle cx="10" cy="10" r="7"/><path d="m15 15 6 6"/>',
	file: '<path d="M5 2h9l5 5v15H5zM14 2v6h5M8 12h8M8 16h8"/>',
	card: '<rect x="2" y="5" width="20" height="14" rx="3"/><path d="M2 10h20M6 15h4"/>',
	store: '<path d="M3 10h18l-2-7H5zM4 10v11h16V10M9 21v-7h6v7"/>',
	close: '<path d="m6 6 12 12M6 18 18 6"/>',
	clock: '<circle cx="12" cy="12" r="9"/><path d="M12 7v6l4 2"/>',
	link: '<path d="M14 3h7v7M21 3 10 14M10 4H3v17h17v-7"/>',
};
const icon = (name, cls = "") =>
	`<svg class="icon ${cls}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${
		icons[name] || icons.file
	}</svg>`;
const esc = (value) =>
	String(value ?? "").replace(
		/[&<>"']/g,
		(char) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[char]
	);
const route = (doctype, name) =>
	`/desk/${doctype.toLowerCase().replaceAll(" ", "-")}${name ? `/${encodeURIComponent(name)}` : ""}`;
const modules = () => state.data?.modules || [];
const moduleFor = (key) => modules().find((item) => item.key === key);
const mainModules = () =>
	modules().filter((item) =>
		["sales", "purchasing", "stock", "accounting", "people", "tasks"].includes(item.key)
	);
const help = (key, label = "Learn more") =>
	`<button class="help-button" data-help="${key}" aria-label="${label}" title="${label}">?</button>`;
const helpContent = {
	flow: [
		"Follow the business flow",
		"Each stage opens the documents you are permitted to read. Counts include active records; they are not cash balances or a promise that the next stage is ready. Purchasing and receiving are optional branches when goods are needed. Services follow a shorter journey. Partial deliveries, invoices, and payments remain linked in the advanced workspace.",
	],
	profiles: [
		"Choose how your business works",
		"Enable Trading, Retail, Services, or a combination. These settings are shared across this site. The starting profile suggests a home mode for users without a saved preference. Changes do not alter transactions, company currencies, permissions, or accounting rules.",
	],
	modes: [
		"Three ways to work",
		"Business flow connects departments. App workspace gives you quick access to business apps. My workspace focuses on your assigned work. Switch at any time: your choice is saved to your account without changing permissions.",
	],
	themes: [
		"Make yourself at home",
		"Choose Colorful, Premium Light, or Premium Dark. Your theme is saved to your account. All themes keep the same capabilities and ebos identity.",
	],
	company: [
		"Company scope",
		"Only companies available to your user are listed. Company-linked business records are filtered by the selected company and normal document permissions. Your personal assigned tasks can span companies and are shown separately.",
	],
	work: [
		"Work needing attention",
		"These are your most recently modified active documents, limited to six per category. Open a record to see its full state and permitted next actions. Counts and records are fetched from ebos; empty states never use sample transactions.",
	],
};

async function api(method, args = {}, post = false) {
	const url = `/api/method/erpnext.ebos.${/^(sales|purchases|accounting)\./.test(method) ? method : `api.${method}`}`;
	const response = await fetch(post ? url : `${url}?${new URLSearchParams(args)}`, {
		method: post ? "POST" : "GET",
		credentials: "same-origin",
		headers: {
			"Content-Type": "application/json",
			...(post ? { "X-Frappe-CSRF-Token": boot.csrf_token || "" } : {}),
		},
		...(post ? { body: JSON.stringify(args) } : {}),
	});
	if (!response.ok) {
		if (response.status === 401 || response.status === 403)
			throw new Error(
				"Your session or permissions have changed. Sign in again or contact your administrator."
			);
		let message = "We could not complete that request. Please try again.";
		try {
			const body = await response.json();
			const messages = JSON.parse(body._server_messages || "[]");
			if (messages.length) {
				const detail = JSON.parse(messages[0]).message;
				if (typeof detail === "string")
					message = new DOMParser().parseFromString(detail, "text/html").body.textContent;
			}
		} catch {
			/* Keep the fallback for responses without a public validation message. */
		}
		throw new Error(message);
	}
	const data = await response.json();
	if (!Object.hasOwn(data, "message"))
		throw new Error("This workspace needs a connected ebos site to load business data.");
	return data.message;
}

let requestVersion = 0;
async function load(company = "") {
	const version = ++requestVersion;
	state.loading = true;
	state.error = "";
	render();
	try {
		const data = await api("get_workspace", company ? { company } : {});
		if (version !== requestVersion) return;
		const firstLoad = !state.data;
		state.data = data;
		if (!moduleFor(state.tab))
			state.tab = ["sales", "purchasing", "accounting"].find(moduleFor) || "sales";
		if (firstLoad) Object.assign(state, data.preferences);
		if (!data.settings.profiles.includes(state.profile)) state.profile = data.settings.default_profile;
		if (firstLoad) state.profile = data.settings.default_profile;
	} catch (error) {
		if (version !== requestVersion) return;
		state.data = null;
		state.error = error.message;
	} finally {
		if (version === requestVersion) {
			state.loading = false;
			render();
		}
	}
}

function sidebar() {
	return `<aside class="sidebar" id="navigation" aria-label="Main navigation">
		<button class="icon-button mobile-close" data-action="menu" aria-label="Close navigation">${icon(
			"close"
		)}</button><a href="/ebos" class="brand" aria-label="ebos home"><img src="/assets/erpnext/ebos/logo.svg" alt="ebos" width="139" height="49"><span>esafe business operating system</span></a>
		<nav><button data-section="overview" class="nav-item ${state.section === "overview" ? "active" : ""}" ${
			state.section === "overview" ? 'aria-current="page"' : ""
		}>${icon("home")}Overview</button>
		${mainModules()
			.map(
				(item) =>
					`<button data-section="${item.key}" class="nav-item ${
						state.section === item.key ? "active" : ""
					}" ${state.section === item.key ? 'aria-current="page"' : ""}>${icon(item.icon)}${esc(
						item.key === "accounting" ? "Easy Accounting" : item.label
					)}</button>`
			)
			.join(
				""
			)}${state.data?.easy_accounting && !moduleFor("accounting") ? `<button data-section="accounting" class="nav-item ${state.section === "accounting" ? "active" : ""}">${icon("calculator")}Easy Accounting</button>` : ""}</nav>
		<div class="sidebar-bottom">${
			state.data?.can_configure
				? `<button class="nav-item" data-action="setup">${icon("settings")}Business setup</button>`
				: ""
		}<a class="nav-item" href="/desk/home">${icon(
			"link"
		)}Advanced workspace</a><a class="sidebar-user" href="/desk/user/${encodeURIComponent(
			boot.user || ""
		)}"><span class="avatar">${esc(initials())}</span><span>${esc(
			boot.full_name || "Your workspace"
		)}<small>My account</small></span></a></div>
	</aside>`;
}

function initials() {
	return (boot.full_name || "ebos")
		.split(/\s+/)
		.slice(0, 2)
		.map((part) => part[0])
		.join("")
		.toUpperCase();
}

function render() {
	const focused = document.activeElement?.id;
	document.documentElement.dataset.theme = state.theme;
	root.innerHTML = `${sidebar()}<div class="workspace"><header class="topbar"><div class="breadcrumb"><button class="icon-button mobile-menu" data-action="menu" aria-label="Toggle navigation" aria-expanded="false" aria-controls="navigation">${icon(
		"menu"
	)}</button><span>Workspace</span><span class="slash">/</span><strong>${esc(
		state.section === "overview"
			? "Overview"
			: state.section === "accounting"
				? "Easy Accounting"
				: moduleFor(state.section)?.label || "Overview"
	)}</strong></div><div class="company-control"><label for="company">Company</label><select id="company" ${
		!state.data?.companies.length || state.loading ? "disabled" : ""
	}><option value="">${state.data?.companies.length ? "Select company" : "No company selected"}</option>${(
		state.data?.companies || []
	)
		.map(
			(c) =>
				`<option value="${esc(c.name)}" ${c.name === state.data.company ? "selected" : ""}>${esc(
					c.name
				)}</option>`
		)
		.join("")}</select>${help("company", "About company scope")}<span class="avatar desktop-avatar">${esc(
		initials()
	)}</span></div></header>
	<main id="main" tabindex="-1"><div class="page-heading"><div><h1>${
		state.section === "overview"
			? "Your business, connected."
			: esc(
					state.section === "accounting"
						? "Easy Accounting"
						: moduleFor(state.section)?.label || "Your workspace"
				)
	}</h1><p>${
		state.section === "overview"
			? "See what needs attention. Know what comes next."
			: "Your work, with a clear next step."
	}</p></div><div class="page-actions"><button class="button" data-action="refresh" ${
		state.loading ? "disabled" : ""
	}>${icon("refresh", state.loading ? "spin" : "")}<span>${
		state.loading ? "Refreshing…" : "Refresh"
	}</span></button><button class="button primary" data-action="create" ${
		!modules().some((m) => m.can_create) ? "disabled" : ""
	}>${icon("plus")}Create new</button></div></div>
	<div class="workspace-controls"><div class="mode-tabs" role="group" aria-label="Home mode">${[
		["flow", "Business flow"],
		["apps", "App workspace"],
		["role", "My workspace"],
	]
		.map(
			([mode, label]) =>
				`<button data-mode="${mode}" ${state.saving ? "disabled" : ""} aria-pressed="${
					state.mode === mode
				}" class="${state.mode === mode ? "selected" : ""}">${label}</button>`
		)
		.join("")}</div><div class="theme-control">${help(
		"modes",
		"About home modes"
	)}<label class="sr-only" for="theme">Theme</label><select id="theme" ${
		state.saving ? "disabled" : ""
	}><option value="colorful" ${
		state.theme === "colorful" ? "selected" : ""
	}>Colorful</option><option value="light" ${
		state.theme === "light" ? "selected" : ""
	}>Premium Light</option><option value="dark" ${
		state.theme === "dark" ? "selected" : ""
	}>Premium Dark</option></select>${help("themes", "About themes")}</div></div>
	${
		state.error
			? `<div class="notice error" role="alert">${icon(
					"link"
				)}<div><strong>Workspace connection unavailable</strong><p>${esc(
					state.error
				)}</p></div><button class="button" data-action="refresh">Try again</button></div>`
			: ""
	}
	${
		state.loading && !state.data
			? '<div class="notice" role="status">Loading your permitted business records…</div>'
			: ""
	}
	${
		state.section !== "overview"
			? sectionView()
			: state.mode === "apps"
				? appView()
				: state.mode === "role"
					? personalView()
					: flowView()
	}
	<footer>${
		state.loading ? "Updating workspace" : state.data ? "Connected workspace" : "Awaiting site connection"
	}<span>Company permissions apply</span></footer></main></div><div id="toast" class="toast" role="status" hidden></div>`;
	if (focused) document.getElementById(focused)?.focus({ preventScroll: true });
	if (state.section === "accounting" && state.data && !state.error) {
		mountAccounting(root.querySelector("#easy-accounting"), {
			api,
			dialog,
			esc,
			route,
			company: state.data.company,
		});
	}
}

function flowView() {
	const steps =
		state.profile === "Services"
			? [
					["sales", "Sales order"],
					["tasks", "Deliver service"],
					["accounting", "Invoice"],
					["payments", "Payment"],
				]
			: state.profile === "Retail"
				? [
						["sales", "Sales order"],
						["stock", "Check stock"],
						["delivery", "Deliver"],
						["accounting", "Invoice"],
						["payments", "Payment"],
					]
				: [
						["sales", "Sales order"],
						["purchasing", "Purchase"],
						["receiving", "Receive"],
						["delivery", "Deliver"],
						["accounting", "Invoice"],
						["payments", "Payment"],
					];
	return `<section class="flow-panel" aria-labelledby="flow-title"><div class="section-heading"><div><h2 id="flow-title">${
		state.profile === "Services"
			? "From a new client to a job well done"
			: "From first order to final payment"
	}</h2><div class="profile-line"><label class="sr-only" for="profile">Business profile</label><select id="profile" class="quiet-select">${(
		state.data?.settings.profiles || [state.profile]
	)
		.map((p) => `<option ${p === state.profile ? "selected" : ""}>${esc(p)}</option>`)
		.join("")}</select><span>workflow</span></div></div>${help(
		"flow",
		"How the business flow works"
	)}${moduleFor("sales") ? '<button class="button primary" data-action="sales-journeys">Sales journeys</button>' : ""}${moduleFor("purchasing") ? '<button class="button" data-action="purchase-journeys">Purchase journeys</button>' : ""}</div>
	<div class="flow-stages" style="--stage-count:${steps.length}">${steps
		.map(([key, label], index) => {
			const item = moduleFor(key);
			return `<div class="stage-wrap"><button class="stage" ${
				item ? `data-open="${key}"` : "disabled"
			} aria-label="${esc(label)}: ${
				item ? `${item.count} active records` : "not available"
			}"><span class="stage-icon color-${index}">${icon(
				{ accounting: "file", receiving: "box", delivery: "truck", payments: "card" }[key] ||
					item?.icon ||
					"file"
			)}</span><strong>${label}</strong><span class="stage-count">${
				item ? item.count.toLocaleString() : "—"
			}</span><span class="stage-link">${item ? "View work" : "Not available"}</span></button>${
				index < steps.length - 1 ? icon("arrow", "flow-arrow") : ""
			}</div>`;
		})
		.join("")}</div></section>
	<div class="overview-bottom">${workPanel()}<aside class="guidance"><section class="setup-card"><h2>Make it yours</h2><div class="setup-copy">${icon(
		"store"
	)}<div><h3>${esc(
		state.profile
	)} business profile</h3><p>Set up the way your business works.</p></div></div>${
		state.data?.can_configure
			? '<button class="button primary" data-action="setup">Business setup</button>'
			: `<button class="button" data-help="profiles">About business profiles</button>`
	}</section><button class="guidance-link" data-help="flow"><span class="question-mark">?</span><span>A little guidance, right where you need it.</span>${icon(
		"arrow"
	)}</button></aside></div>`;
}

function workPanel(key = state.tab) {
	const item = moduleFor(key);
	const tabs = ["sales", "purchasing", "accounting"].map(moduleFor).filter(Boolean);
	return `<section class="work-panel"><div class="section-heading"><h2>Work needing attention</h2>${help(
		"work",
		"About this work queue"
	)}</div><div class="queue-toolbar"><div class="queue-tabs" role="group" aria-label="Work category">${tabs
		.map(
			(m) =>
				`<button data-tab="${m.key}" aria-pressed="${key === m.key}" class="${
					key === m.key ? "selected" : ""
				}">${esc(m.label)}</button>`
		)
		.join("")}</div></div>${recordTable(item)}</section>`;
}

function recordTable(item) {
	const rows = item?.records || [];
	if (!rows.length)
		return `<div class="empty-state">${icon("file")}<h3>${
			state.data ? "Nothing to show yet" : "Your work belongs here"
		}</h3><p>${
			state.data
				? "Your permitted documents will appear here."
				: "Connect to your ebos site to see real business records."
		}</p>${
			item?.can_create
				? `<a class="text-link" href="${route(
						item.doctype,
						`new-${item.doctype.toLowerCase().replaceAll(" ", "-")}`
					)}">Create ${esc(item.doctype)} ${icon("arrow")}</a>`
				: ""
		}</div>`;
	return `<div class="record-list">${rows
		.map(
			(row) =>
				`${
					["sales", "purchasing"].includes(item.key)
						? `<button class="record-row journey-order" data-journey="${esc(row.name)}" data-journey-kind="${item.key}">`
						: `<a class="record-row" href="${route(item.doctype, row.name)}">`
				}<span class="record-icon">${icon(
					item.icon
				)}</span><span class="record-content"><strong>${esc(row.name)}</strong><small>${esc(
					row[item.party_field] || item.doctype
				)}</small></span><span class="record-status">${esc(row.status || "Active")}</span>${icon(
					"arrow"
				)}${["sales", "purchasing"].includes(item.key) ? "</button>" : "</a>"}`
		)
		.join("")}</div><a class="view-all" href="${route(item.doctype)}">View all ${esc(
		item.label.toLowerCase()
	)}${icon("arrow")}</a>`;
}

function appView() {
	const term = state.search.toLowerCase();
	const items = [
		...modules().map((m) => (m.key === "accounting" ? { ...m, label: "Easy Accounting" } : m)),
		...(state.data?.easy_accounting && !moduleFor("accounting")
			? [{ key: "accounting", label: "Easy Accounting", doctype: "", icon: "calculator", count: 0 }]
			: []),
		...(state.data?.connected_apps || []).map((app) => ({ ...app, doctype: "", icon: "link" })),
	];
	return `<section class="app-panel"><div class="section-heading"><div><h2>A place for every part of your business</h2><p>Open an app and keep things moving.</p></div><label class="search-box">${icon(
		"search"
	)}<input id="app-search" type="search" placeholder="Find an app" value="${esc(
		state.search
	)}" aria-label="Find an app"></label></div><div class="app-grid">${
		items
			.map(
				(m, i) =>
					`<${m.route ? "a" : "button"} ${
						m.route ? `href="${esc(m.route)}"` : ""
					} class="app-tile" data-search="${esc(`${m.label} ${m.doctype}`.toLowerCase())}" ${
						`${m.label} ${m.doctype}`.toLowerCase().includes(term) ? "" : "hidden"
					} data-open="${esc(m.key)}"><span class="app-icon color-${i % 6}">${icon(
						m.icon
					)}</span><strong>${esc(m.label)}</strong><span>${
						m.key === "accounting"
							? "Bills, payments and cash flow"
							: m.route
								? esc(m.description)
								: `${m.count.toLocaleString()} active records`
					}</span>${icon("arrow")}</${m.route ? "a" : "button"}>`
			)
			.join("") ||
		'<div class="empty-state"><h3>No apps to display</h3><p>Available apps depend on your site connection and permissions.</p></div>'
	}</div><p class="search-empty" ${
		items.some((m) => `${m.label} ${m.doctype}`.toLowerCase().includes(term)) || !items.length
			? "hidden"
			: ""
	} role="status">No apps match your search.</p></section>${advancedAccess()}`;
}

function advancedAccess() {
	return `<section class="advanced-panel"><div class="section-heading"><div><h2>Advanced tools for your whole business.</h2><p>Open the complete tools, detailed forms, and reports your role allows.</p></div><a class="button" href="/desk/home">Advanced workspace ${icon(
		"link"
	)}</a></div><div class="advanced-links">${(state.data?.advanced_apps || [])
		.map(
			(app) => `<a href="${route(app.doctype)}">${icon(app.icon)}${esc(app.label)}${icon("arrow")}</a>`
		)
		.join("")}</div></section>`;
}

function personalView() {
	const tasks = state.data?.tasks || [];
	return `<section class="personal-panel"><div class="section-heading"><div><h2>Your day, a little clearer.</h2><p>Open tasks assigned to you, across your companies.</p></div><a class="button" href="/desk/todo">All my tasks ${icon(
		"arrow"
	)}</a></div>${
		tasks.length
			? `<div class="record-list">${tasks
					.map((task) => {
						return `<a class="record-row" href="${route(
							"ToDo",
							task.name
						)}"><span class="record-icon">${icon(
							"check"
						)}</span><span class="record-content"><strong>${esc(
							task.description
						)}</strong><small>${esc(
							task.reference_type || "Personal task"
						)}</small></span><span class="record-status">${esc(
							task.date || "No due date"
						)}</span>${icon("arrow")}</a>`;
					})
					.join("")}</div>`
			: '<div class="empty-state">' +
				icon("check") +
				"<h3>A clear task list</h3><p>Your open assigned tasks will appear here.</p></div>"
	}</section>${appView()}`;
}

function sectionView() {
	if (state.section === "accounting") return '<div id="easy-accounting"></div>';
	const m = moduleFor(state.section);
	return m
		? `<section class="work-panel module-panel"><div class="section-heading"><div><h2>${esc(
				m.label
			)} workspace</h2><p>${m.count.toLocaleString()} active records you can access</p></div><a class="button" href="${route(
				m.doctype
			)}">Open ${esc(m.doctype)} ${icon("arrow")}</a></div>${recordTable(m)}</section>`
		: '<div class="empty-state"><h3>This app is not available</h3><p>Return to Overview or ask your administrator for access.</p></div>';
}

function toast(message) {
	const el = document.querySelector("#toast");
	el.textContent = message;
	el.hidden = false;
	clearTimeout(toast.timer);
	toast.timer = setTimeout(() => {
		el.hidden = true;
	}, 5000);
}

function dialog(title, content) {
	const trigger = document.activeElement;
	document.querySelector("#ebos-dialog")?.remove();
	const el = document.createElement("dialog");
	el.id = "ebos-dialog";
	el.className = "ebos-dialog";
	el.setAttribute("aria-labelledby", "dialog-title");
	el.innerHTML = `<div class="dialog-header"><h2 id="dialog-title">${esc(
		title
	)}</h2><button class="icon-button" data-close aria-label="Close">${icon(
		"close"
	)}</button></div>${content}`;
	document.body.append(el);
	el.querySelector("[data-close]").addEventListener("click", () => el.close());
	el.addEventListener("click", (event) => {
		if (event.target === el) {
			const r = el.getBoundingClientRect();
			if (
				event.clientX < r.left ||
				event.clientX > r.right ||
				event.clientY < r.top ||
				event.clientY > r.bottom
			)
				el.close();
		}
	});
	el.addEventListener(
		"close",
		() => {
			el.remove();
			if (trigger?.isConnected) trigger.focus();
			else document.querySelector("#main")?.focus();
		},
		{ once: true }
	);
	el.showModal();
	return el;
}

async function orderJourneys(purchase = false) {
	const party = purchase ? "supplier" : "customer";
	const namespace = purchase ? "purchases" : "sales";
	const el = dialog(
		purchase ? "Purchase journeys" : "Sales journeys",
		`<form class="journey-search"><label class="field-label" for="sales-search">Find an order or ${party}</label><input id="sales-search" name="search" type="search" maxlength="120" placeholder="Order number or ${party}"><button class="button" type="submit">Search</button></form><div class="journey-results" aria-live="polite"></div>`
	);
	let offset = 0;
	let version = 0;
	async function search() {
		const request = ++version;
		const results = el.querySelector(".journey-results");
		results.innerHTML = '<p role="status">Loading orders…</p>';
		try {
			const data = await api(`${namespace}.list_${purchase ? "purchase" : "sales"}_orders`, {
				search: el.querySelector("input").value,
				company: state.data?.company || "",
				start: offset,
			});
			if (!el.open || request !== version) return;
			results.innerHTML = `<p class="field-help">${esc(state.data?.company || "Your permitted companies")} · Includes drafts, completed, and cancelled orders.</p>${data.orders.length ? data.orders.map((order) => `<button class="record-row journey-order" data-order="${esc(order.name)}"><span class="record-content"><strong>${esc(order.name)}</strong><small>${esc(order[purchase ? "supplier" : "customer"])} · ${esc(order.status)}</small></span>${icon("arrow")}</button>`).join("") : "<p>No permitted orders match this search.</p>"}<div class="dialog-actions"><button class="button" data-page="previous" ${offset === 0 ? "disabled" : ""}>Previous</button><button class="button" data-page="next" ${data.has_more ? "" : "disabled"}>Next</button></div>`;
			results.querySelectorAll("[data-order]").forEach((button) => {
				button.onclick = () => orderJourney(button.dataset.order, purchase);
			});
			results.querySelectorAll("[data-page]").forEach((button) => {
				button.onclick = () => {
					offset = Math.max(0, offset + (button.dataset.page === "next" ? 20 : -20));
					search();
				};
			});
		} catch (error) {
			if (el.open && request === version)
				results.innerHTML = `<p role="alert">${esc(error.message)}</p>`;
		}
	}
	el.querySelector("form").onsubmit = (event) => {
		event.preventDefault();
		offset = 0;
		search();
	};
	await search();
}

async function orderJourney(name, purchase = false) {
	const namespace = purchase ? "purchases" : "sales";
	const orderType = purchase ? "Purchase Order" : "Sales Order";
	const invoiceType = purchase ? "Purchase Invoice" : "Sales Invoice";
	const el = dialog(
		`${purchase ? "Purchase" : "Sales"} journey · ${name}`,
		'<div class="journey-body" aria-live="polite"></div>'
	);
	el.classList.add("sales-journey");
	const body = el.querySelector(".journey-body");
	const money = (value, currency) =>
		`${esc(currency)} ${Number(value || 0).toLocaleString(undefined, { maximumFractionDigits: 2 })}`;
	const percentage = (value) => Math.max(0, Math.min(100, Number(value) || 0));
	const progress = (label, value, note) =>
		`<section class="journey-progress"><h3>${label}</h3><progress max="100" value="${percentage(value)}" aria-label="${label}"></progress><p>${esc(note)}</p></section>`;
	const documents = (title, doctype, rows) =>
		`<section class="journey-documents"><h3>${title}</h3>${rows.length ? rows.map((row) => `<a class="record-row" href="${route(doctype, row.name)}"><span class="record-content"><strong>${esc(row.name)}</strong><small>${esc(row.status || ["Draft", "Submitted", "Cancelled"][row.docstatus])}${row.is_return ? " · Return / credit" : ""}</small>${doctype.endsWith("Invoice") ? `<small>${money(row.outstanding_amount, row.party_account_currency || row.currency)} outstanding · ${money(row.grand_total, row.currency)} total</small>` : ""}</span>${icon("link")}</a>`).join("") : '<p class="field-help">No linked documents visible to your account.</p>'}</section>`;
	const actionView = (action, index) => {
		const today = new Date();
		const localDate = `${today.getFullYear()}-${String(today.getMonth() + 1).padStart(2, "0")}-${String(today.getDate()).padStart(2, "0")}`;
		const billFields =
			purchase && ["bill_order", "bill_receipt"].includes(action.kind) && action.enabled
				? `<label>Supplier bill number<input name="bill_no" maxlength="140" required placeholder="Number on the supplier�s bill"></label><label>Supplier bill date<input name="bill_date" type="date" required></label>`
				: "";
		return `<form class="journey-action" aria-describedby="journey-feedback"><div class="journey-payment">${billFields}${action.kind === "payment" && action.enabled ? `<label>Amount (${esc(action.currency)})<input name="amount" type="number" min="0.000001" step="any" max="${esc(action.amount)}" value="${esc(action.amount)}" required></label><label>Payment reference<input name="reference_no" maxlength="140" required placeholder="Bank or receipt reference"></label><label>Payment date<input name="reference_date" type="date" value="${localDate}" required></label><p class="field-help">Uses the configured company bank/cash account. Review the account, exchange rate, and receipt in the draft.</p>` : ""}</div><button type="submit" class="button primary" data-sales-step="${index}" ${action.enabled ? "" : "disabled"}>${esc(action.label)}</button>${action.reason ? `<p class="field-help">${esc(action.reason)}</p>` : ""}</form>`;
	};
	async function refresh() {
		body.innerHTML = '<p role="status">Loading linked documents…</p>';
		try {
			const data = await api(`${namespace}.get_${purchase ? "purchase" : "sales"}_journey`, { name });
			if (!el.open) return;
			const order = data.order;
			const submittedInvoices = data.invoices.filter((row) => row.docstatus === 1 && !row.is_return);
			const settled = submittedInvoices.filter((row) => Number(row.outstanding_amount) <= 0).length;
			body.innerHTML = `<p class="dialog-intro">${esc(order[purchase ? "supplier" : "customer"])} · ${esc(order.company)} · ${money(order.grand_total, order.currency)} · ${esc(order.status)}</p>
			<div class="journey-progress-grid">${progress(purchase ? "1. Purchase order" : "1. Sales order", order.docstatus === 1 ? 100 : 0, ["Draft — review and submit the order", "Submitted", "Cancelled — no next actions"][order.docstatus])}${progress(purchase ? "2. Receive goods" : "2. Delivery", purchase ? (data.receipt_required ? order.per_received : 100) : order.skip_delivery_note ? 100 : order.per_delivered, purchase ? (data.receipt_required ? `${Number(order.per_received || 0).toFixed(1)}% received` : "Goods receipt not required") : order.skip_delivery_note ? "Delivery note not required" : `${Number(order.per_delivered || 0).toFixed(1)}% delivered`)}${progress(purchase ? "3. Supplier bill" : "3. Invoicing", order.per_billed, `${Number(order.per_billed || 0).toFixed(1)}% billed`)}${progress("4. Settlement", submittedInvoices.length ? (settled / submittedInvoices.length) * 100 : 0, `${settled} of ${submittedInvoices.length} visible submitted ${purchase ? "bills" : "invoices"} settled`)}</div>
			<section class="journey-documents"><h3>Payment and settlement</h3><p>Review each submitted invoice’s outstanding balance below. Partial payments reduce that invoice’s balance; a draft payment does not settle it.</p></section>
			<section class="journey-next"><h3>Next actions</h3><p class="field-help">Prepare a draft, check quantities, dates, warehouses or bank accounts, then submit in the full form. ${purchase ? "Supplier bill actions cover the selected receipt; payment actions cover the selected bill." : "Invoice actions cover the selected delivery note; payment actions cover the selected invoice."} Sources can include other orders.</p>${data.actions.length ? data.actions.map(actionView).join("") : "<p>No available next actions. Review the order status, linked documents, and your permissions.</p>"}<p id="journey-feedback" class="journey-feedback" role="status"></p></section>
			${documents(purchase ? "Goods receipts" : "Deliveries", purchase ? "Purchase Receipt" : "Delivery Note", purchase ? data.receipts : data.deliveries)}${documents(purchase ? "Supplier bills and balances" : "Invoices and balances", invoiceType, data.invoices)}${documents("Payment entries", "Payment Entry", data.payments)}
			<p class="field-help">${esc(data.notice)}</p><div class="dialog-actions"><a class="button" href="${route(orderType, name)}">Open ${orderType}</a><button class="button" data-sales-refresh>Refresh progress</button></div>`;
			body.querySelector("[data-sales-refresh]").onclick = refresh;
			body.querySelectorAll("[data-sales-step]").forEach((button) => {
				button.closest("form").onsubmit = async (event) => {
					event.preventDefault();
					const values = Object.fromEntries(new FormData(event.target));
					const action = data.actions[Number(button.dataset.salesStep)];
					body.querySelectorAll("[data-sales-step], [data-sales-refresh]").forEach((b) => {
						b.disabled = true;
					});
					const feedback = body.querySelector(".journey-feedback");
					feedback.textContent = "Preparing draft…";
					try {
						const draft = await api(
							`${namespace}.prepare_${purchase ? "purchase" : "sales"}_step`,
							{ ...values, name, kind: action.kind, source: action.source },
							true
						);
						await refresh();
						if (!el.open) return;
						(body.querySelector(".journey-feedback") || body).insertAdjacentHTML(
							"beforeend",
							`Draft ready. <a class="text-link" href="${route(draft.doctype, draft.name)}">Review ${esc(draft.name)}</a>`
						);
					} catch (error) {
						feedback.textContent = error.message;
						body.querySelectorAll("[data-sales-step]").forEach((b) => {
							b.disabled = !data.actions[Number(b.dataset.salesStep)].enabled;
						});
						const refreshButton = body.querySelector("[data-sales-refresh]");
						if (refreshButton) refreshButton.disabled = false;
					}
				};
			});
		} catch (error) {
			if (el.open) {
				body.innerHTML = `<p role="alert">${esc(error.message)}</p><button class="button" data-retry>Try again</button>`;
				body.querySelector("[data-retry]").onclick = refresh;
			}
		}
	}
	await refresh();
}

async function setup() {
	if (!state.data?.can_configure) return;
	const el = dialog("Business setup", '<p role="status">Loading your settings…</p>');
	try {
		const data = await api("get_setup");
		if (!el.open) return;
		el.insertAdjacentHTML(
			"beforeend",
			`<form id="setup-form"><p class="dialog-intro">One setup for your whole business. Existing transactions and company permissions stay intact.</p><fieldset><legend>Business profiles</legend>${[
				"Trading",
				"Retail",
				"Services",
			]
				.map(
					(p) =>
						`<label class="profile-option"><input name="profiles" type="checkbox" value="${p}" ${
							data.profiles.includes(p) ? "checked" : ""
						}><span><strong>${p}</strong><small>${
							{
								Trading: "Buy, receive, sell, and deliver goods.",
								Retail: "Focus on stock, sales, and getting paid.",
								Services: "Connect clients, assigned work, and invoicing.",
							}[p]
						}</small></span></label>`
				)
				.join(
					""
				)}</fieldset><label class="field-label" for="default-profile">Starting profile</label><select id="default-profile" name="default_profile">${[
				"Trading",
				"Retail",
				"Services",
			]
				.map((p) => `<option ${p === data.default_profile ? "selected" : ""}>${p}</option>`)
				.join(
					""
				)}</select><label class="field-label" for="country">Country</label><select id="country" name="country"><option value="">Choose a country</option>${data.countries
				.map((c) => `<option ${c === data.country ? "selected" : ""}>${esc(c)}</option>`)
				.join(
					""
				)}</select><p class="field-help">Country guides setup. Configure currencies, banks, and statutory rules in the relevant company settings.</p><div class="form-error" role="alert" hidden></div><div class="dialog-actions"><button type="button" class="button" id="setup-help">How does setup work?</button><button class="button primary" type="submit">Save setup</button></div></form>`
		);
		el.querySelector('[role="status"]').remove();
		el.querySelector("#setup-help").addEventListener("click", () => {
			const note = el.querySelector(".dialog-intro");
			note.textContent = helpContent.profiles[1];
		});
		el.querySelector("form").addEventListener("submit", async (event) => {
			event.preventDefault();
			const form = event.target;
			const values = new FormData(form);
			const button = form.querySelector('[type="submit"]');
			const errorBox = form.querySelector(".form-error");
			if (!values.getAll("profiles").includes(values.get("default_profile"))) {
				errorBox.textContent = "Enable the starting business profile before saving.";
				errorBox.hidden = false;
				return;
			}
			button.disabled = true;
			button.textContent = "Saving…";
			try {
				await api(
					"save_setup",
					{
						profiles: values.getAll("profiles"),
						default_profile: values.get("default_profile"),
						country: values.get("country"),
					},
					true
				);
				el.close();
				await load(state.data?.company);
				toast("Business setup saved.");
			} catch (error) {
				errorBox.textContent = error.message;
				errorBox.hidden = false;
			} finally {
				button.disabled = false;
				button.textContent = "Save setup";
			}
		});
	} catch (error) {
		el.querySelector('[role="status"]').textContent = error.message;
	}
}

root.addEventListener("click", async (event) => {
	const button = event.target.closest("button");
	if (!button || button.disabled) return;
	if (button.dataset.journey)
		await orderJourney(button.dataset.journey, button.dataset.journeyKind === "purchasing");
	if (button.dataset.action === "sales-journeys") await orderJourneys();
	if (button.dataset.action === "purchase-journeys") await orderJourneys(true);
	if (button.dataset.help) {
		const [title, text] = helpContent[button.dataset.help];
		dialog(title, `<p class="dialog-intro">${esc(text)}</p>`);
	}
	if (button.dataset.section) {
		state.section = button.dataset.section;
		render();
		document.querySelector("#main").focus();
	}
	if (button.dataset.open) {
		const m = moduleFor(button.dataset.open);
		if (button.dataset.open === "accounting") {
			state.section = "accounting";
			render();
		} else if (m?.key === "sales") await orderJourneys();
		else if (m?.key === "purchasing") await orderJourneys(true);
		else if (m) location.assign(route(m.doctype));
	}
	if (button.dataset.tab) {
		state.tab = button.dataset.tab;
		render();
	}
	if (button.dataset.mode) {
		const previous = state.mode;
		state.mode = button.dataset.mode;
		state.section = "overview";
		state.saving = true;
		render();
		try {
			await api("save_preferences", { mode: state.mode }, true);
		} catch (error) {
			state.mode = previous;
			state.preferenceError = `${error.message} Your home mode was not saved.`;
		} finally {
			state.saving = false;
			render();
			if (state.preferenceError) {
				toast(state.preferenceError);
				state.preferenceError = "";
			}
		}
	}
	if (button.dataset.action === "refresh") await load(state.data?.company);
	if (button.dataset.action === "menu") {
		const open = document.querySelector(".sidebar").classList.toggle("is-open");
		document.querySelector(".mobile-menu").setAttribute("aria-expanded", String(open));
		if (!open) document.querySelector(".mobile-menu").focus();
	}
	if (button.dataset.action === "setup") await setup();
	if (button.dataset.action === "create")
		dialog(
			"Create new",
			`<p class="dialog-intro">Start with a document. Your normal permissions and validations apply.</p><div class="create-list">${modules()
				.filter((m) => m.can_create)
				.map(
					(m) =>
						`<a href="${route(
							m.doctype,
							`new-${m.doctype.toLowerCase().replaceAll(" ", "-")}`
						)}">${icon(m.icon)}${esc(m.doctype)}${icon("arrow")}</a>`
				)
				.join("")}</div>`
		);
});

root.addEventListener("change", async (event) => {
	if (event.target.id === "company") await load(event.target.value);
	if (event.target.id === "profile") {
		state.profile = event.target.value;
		render();
	}
	if (event.target.id === "theme") {
		const previous = state.theme;
		state.theme = event.target.value;
		state.saving = true;
		render();
		try {
			await api("save_preferences", { theme: state.theme }, true);
		} catch (error) {
			state.theme = previous;
			state.preferenceError = `${error.message} Your theme was not saved.`;
		} finally {
			state.saving = false;
			render();
			if (state.preferenceError) {
				toast(state.preferenceError);
				state.preferenceError = "";
			}
		}
	}
});
root.addEventListener("input", (event) => {
	if (event.target.id === "app-search") {
		state.search = event.target.value;
		let visible = 0;
		root.querySelectorAll(".app-tile").forEach((tile) => {
			tile.hidden = !tile.dataset.search.includes(state.search.toLowerCase());
			if (!tile.hidden) visible++;
		});
		const empty = root.querySelector(".search-empty");
		if (empty) empty.hidden = visible > 0 || !root.querySelectorAll(".app-tile").length;
	}
});
document.addEventListener("keydown", (event) => {
	if (event.key === "Escape") {
		document.querySelector(".sidebar")?.classList.remove("is-open");
		document.querySelector(".mobile-menu")?.setAttribute("aria-expanded", "false");
	}
});
load();

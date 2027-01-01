# ebos implementation plan
Version 1.0 — proposed implementation sequence
Implementation has started locally. The workspace foundation, advanced feature entry points, custom-app launcher registry, and guided sales/purchase journeys with draft preparation are implemented. ebos product branding now includes supported install/migrate settings. Cloud installation and live transaction validation remain outstanding; see [build status](BUILD_STATUS.md), [sales journey QA](sales-journey-qa.md), and [purchase journey QA](purchase-journey-qa.md).

Easy Accounting now has document/ledger tables, recurring draft expenses, multi-currency display, private receipts,
manual payment drafts, bank setup and cash-position tracking. This advances Milestone 3 locally; its live-site exit
gate remains open. See [accounting QA](accounting-qa.md).

## Outcome and agreed scope
Deliver a beautiful, fast, guided business workspace, deployed and managed through ESAFE Cloud. Users select Trading, Retail, Services, or combined activities, understand cross-department business flow, and see the next permitted action.

Shared system setup covers profiles, workflows, and automation configuration; transactions remain company scoped. Users can switch Business Flow, App Workspace, and Role Workspace, with their choice remembered. All three visual themes remain available, initially Colorful App Workspace, with the latest lime/black ebos identity.

New workflows must have equal desktop/mobile capabilities. Provide contextual question-mark help. Keep advanced ERPNext screens available to authorized users. Reuse ledgers, transaction validation, permissions, and framework APIs.

Additional scope: recurring expenses and multi-currency payment tracking; recruitment and broad HR; Sri Lanka payroll, EPF/ETF and incentives; WhatsApp; employee/customer AI Chat and Agent modes; and Google Calendar viewing. Delivery is phased. Specific bank integrations are deferred.

## Architecture proposal
Use app-owned routes, components, styles, and permission-checked Python APIs inside the existing ERPNext build. Inspect the actual Frappe runtime before selecting one supported frontend stack. Existing Vue islands and the standalone banking frontend are precedents, not a commitment to maintain two stacks.

Keep framework Desk unmodified. Use supported entry hooks and advanced-screen fallback. Do not rename internal DocTypes/packages as part of branding. Do not build new functionality on the deprecated CRM/support modules.

Configuration domains proposed:
- Shared business setup: active profiles, profile defaults, workflow visibility, and configurable ready-made rules.
- User preferences: home mode and proposed theme preference.
- Automation runs: rule, source/event, company, target document, status, reviewer, outcome, and retry information.
- Integration connections: provider, authorized owner, allowed scope, and connection state; secrets stay server-side.
Final DocType names and migrations follow repository conventions after design review.

## Representative journey
A Trading user opens Business Flow, selects a Sales Order, and sees pending fulfillment. A confirmation creates delivery work under the configured mode. The warehouse confirms readiness before any automatic Delivery Note submission. Submitted delivery can prepare an invoice. The accounting view shows outstanding amounts. A verified manual receipt creates/allocates the normal accounting payment document. Commission accrues proportionally to allocated receipts under the applicable plan.

A repeated background event must reuse its existing target or re-evaluate remaining quantities. It must not duplicate delivery, invoice, payment, or commission records. Partial delivery and partial billing remain separate valid stages. The home overview reads permitted source documents and ledger-backed status; it does not invent a new accounting balance.

## Milestone 0 — Compatible sandbox
Work:
1. Confirm ESAFE Cloud URL/access, source repository branches, test domain/plan, build resources, and synthetic test data.
2. Register the ESAFE ERP test branch as an App Source and place it with a compatible Frappe source in a dedicated Release Group.
3. Select Python/Node/Bench dependencies and builder architecture compatible with the actual commits. The `ebos/version-16` branch uses ERPNext 16.64.2 and declares Frappe >=16.0.0,<17.0.0. Verify compatibility with the selected minor release, especially releases before the upstream baseline's 16.60.0 minimum. Use the Frappe `version-16` source; this current upstream v16 baseline still requires Python 3.14+.
4. Build a Deploy Candidate, deploy its bench, install the sandbox Site, migrate, and verify assets, login, workers, scheduler, and queued jobs.
5. Record pinned commits and backup/restore/rollback steps. Verify HRMS compatibility before its later milestone.

Reviewable result: a reproducible cloud test environment and dependency record.
Exit gate: successful build, installation, migration, login, queued job, and sandbox smoke checks. No production changes.
Evidence: Press App → App Source → App Release → Release Group → Deploy Candidate → build → Deploy → Bench → Site workflow in the cloud repository guides. Do not modify unrelated uncommitted cloud work.

## Milestone 1 — Brand and workspace
Work:
1. Produce reviewed vector logo masters and variants from the approved ebos concept, following the brand guidelines.
2. Design illustrative desktop/mobile screens for onboarding, Business Flow, App Workspace, Role Workspace, and preferences.
3. Implement the ESAFE default entry and app-owned shell with responsive navigation, contextual help, accessible focus, and useful error/empty/loading states.
4. Implement shared profile selection, permitted module visibility, user home preference, and three themes.
5. Connect live task counts and next actions using batched permission-aware reads, pagination, and detailed data on demand.
6. Validate profile changes without deleting or rewriting transactions.

Reviewable result: the branded, connected workspace on phone and desktop.
Exit gate: complete onboarding; all theme/home combinations render; saved home choice persists; forbidden data is absent; flow states match underlying records.
Proposed defaults: Trading → Business Flow; Retail → App Workspace; Services → Role Workspace. Changing a profile previews navigation/default changes and preserves current automation rules. These proposals need approval.

## Milestone 2 — Core journeys and ready-made rules
Work:
1. Add guided sales, purchasing, stock, and invoicing journeys with links to advanced screens.
2. Specify a bounded rule catalog and editable conditions, assignees, schedules, and approval settings.
3. Support Manual suggestions, Prepare for approval drafts/review tasks, and Automatic execution only for actions whose prerequisites are established.
4. Add a durable run identity, atomic execution claim, source-state rechecks, linked targets, visible blocked reasons, retry, and cancellation handling.
5. Coordinate stock reorder with the current scheduler; do not create a competing reorder job.
6. Add purchase receiving assignments and overdue reminders through appropriate framework mechanisms after verifying the installed version.

Initial rule proposals:
| Trigger | Action |
| --- | --- |
| Submitted Sales Order | Prepare delivery work and assign fulfillment |
| Explicit fulfillment readiness | Submit delivery if permitted and complete |
| Reorder evaluation | Prepare or submit Material Request under policy |
| Submitted Delivery Note | Prepare Sales Invoice; submit only under policy |
| Submitted Purchase Order | Assign receiving work |
| Overdue invoice | Create reminder under configured audience/channel |
| Blocked process | Assign an actionable task |

Exit gate: sample sales and purchase journeys succeed; meaningful Python tests cover retries, concurrency, partial quantities, permission denial, manual downstream work, cancellation, and failures. Ledger values retain existing behavior.
Key evidence: SO mapper in selling/doctype/sales_order/mapper.py; DN invoice mapper in stock/doctype/delivery_note/mapper.py; reorder in stock/reorder_item.py. Mapper quantity logic does not itself deduplicate all saved drafts.

## Milestone 3 — Accounting, expenses, and manual payments
Work:
1. Provide receivable, payable, invoice, bill, payment, cash/bank, and reconciliation views using existing accounting sources.
2. Add friendly recurring expense templates for rent, subscriptions, utilities, and other costs using existing recurrence mechanisms.
3. Implement scheduled reminders and bill preparation/submission using process rules.
4. Offer country selection, multiple currencies, banks/accounts, transfer references, receipt attachments, and manual incoming/outgoing payment recording.
5. Support partial allocation and visible verification/reconciliation states. An attachment alone is not proof of settlement.
6. Keep direct bank transfers and provider-specific payment initiation outside this initial milestone.

Exit gate: a recurring bill is generated exactly once, a receipt is reviewed, partial then full payments allocate correctly, and foreign-currency behavior follows existing accounting rules.
Open: exchange-rate policy, variable recurring amounts, missed periods, and target verification/reconciliation roles.

## Milestone 4 — Recruitment and daily HR
Work:
1. Add a compatible HRMS app; reuse its employee, attendance, expense, and payroll foundations.
2. Define the recruitment website destination, posting/application flow, candidate stages, upload limits, and private CV storage.
3. Connect hiring to employee records, positions, responsibilities, rosters, attendance, tasks, advances, claims, and approvals.
4. Draft contracts using approved templates and an explicitly configured AI provider; review through process approval rules.
5. Define retention, access, and candidate/employee visibility.

Exit gate: website application with CV → hiring → reviewed contract → employee setup; representative attendance, roster, task, claim, and advance journeys work on desktop/mobile.
Open: recruitment stages, attendance source/device integration, contract signing, retention, and exact HRMS source. “All HR” is not an unlimited unbounded deliverable.

## Milestone 5 — Sri Lanka payroll and incentives
Work:
1. Verify current statutory setup with authoritative Sri Lanka sources at implementation time; configure EPF/ETF, salary components, allowances, benefits, deductions, advances, and payslips.
2. Allow authorized edits with help, effective dates, and change history; do not silently recalculate approved historical payroll.
3. Implement commission plans based on net sales excluding taxes or gross profit, with editable rates and employee splits.
4. Accrue commission proportionally as each customer receipt is allocated; adjust refunds/reversals without losing audit history.
5. Keep profit sharing, employee equity allocations, and sales commission accounting distinct. Define ownership records separately from any legal share issuance service.

Exit gate: payroll reconciles against approved sample calculations; commissions handle partial payments, split credit, refunds, currency, and payout approval.
Open: gross-profit cost timing, exchange-rate treatment, commission disbursement, profit definition, and equity record boundary. No statutory rates are asserted by this plan.

## Milestone 6 — Connected communication and AI
Work:
1. Select and connect an official supported WhatsApp business provider/account; establish consent, templates where required, message status, webhook handling, and staff handoff.
2. Build an authorized shared inbox linked to business records. Verify customer identity and restrict each customer to their own permitted records.
3. Add internal and customer-facing Chat mode and Agent mode with separate allowed action sets.
4. Route Agent actions through the same server permissions and process approval rules as ordinary automation. Log actions and prevent duplicate effects.
5. Start with explicitly defined tools: permitted lookup, workflow explanation, task preparation, and selected document preparation. These are proposals, not authorization for arbitrary execution.
6. Connect authorized Google Calendar accounts and display selected events alongside tasks, without synchronizing edits.
7. Add connection failure and reconnect states and restrict secrets to server-side storage.

Exit gate: customer isolation, staff handoff, allowed action approval, duplicate request handling, provider failures, and calendar visibility pass sandbox checks.
Open: WhatsApp account/number ownership, AI provider/models, knowledge sources, data handling, calendar selection, and initial agent tool list.

## Later payment integration milestone
Overall goal includes customer collections and outgoing supplier expenses. Dodo remains a candidate for eligible customer collection scenarios; its documented digital-product focus does not establish support for physical retail/trading or supplier payouts. Confirm eligibility before implementation.
Later add country/bank-specific providers, sandbox callbacks, signature verification using established libraries, settlement reconciliation, fees, refunds, and duplicate callback handling. Maintain manual tracking as a fallback.

## Performance and acceptance proposal
Record representative desktop/phone hardware, connection, record counts, concurrent users, and cache state before setting binding targets. Proposed warm-session targets: useful home content within 2 seconds and ordinary navigation within 1 second. Measure median and p95; show immediate progress for longer work. These are design targets pending sandbox baseline.
Check responsive parity, keyboard access, contrast, reduced motion, permissions, translations/font needs, and all theme/home modes. Use synthetic cross-company test data.
For Python behavior changes, use ERPNextTestSuite and targeted regression scenarios. Apply required ruff/format/prettier/eslint/PostgreSQL checks. Do not create implementation-mirroring tests for static labels.
Maintain MariaDB reference results and PostgreSQL compatibility. Use Query Builder and batch linked reads. Never update ledger entries directly.

## Rollout and ownership proposal
Keep independent phase changes in reviewable branches targeting develop, with conventional commits and no unrelated modifications. Promote the same tested app commit set through ESAFE Cloud.
For each release, record build version, migration effects, backup, deployment checks, rollback conditions, and owner. Backups and rollback must cover schema/data compatibility, not just swapping frontend assets.
Suggested reviewers: product owner for behavior/brand, accounting owner for payment and payroll scenarios, HR owner for employment workflows, and technical owner for integration/security/performance checks. Actual people remain to be assigned.

## Dependencies and decision gates

Custom ESAFE apps are part of the architecture. Discover installed apps through their Frappe launcher declarations and optional ebos-specific hooks, honoring the owning app’s permissions. Inspect compatible ESAFE Reports and ESAFE Project Manager capabilities before adding competing reports, commission, project, task, calendar, or communication implementations. Launcher discovery is implemented; shared-data and action adapters require explicit contracts and live validation. See the [integration guide](../../erpnext/ebos/README.md).
| Gate | Required decision or input | Blocks |
| --- | --- | --- |
| Cloud access | URL, source branches, sandbox domain/plan | Milestone 0 |
| Brand production | Exact master geometry, typography/license, final color proof | Milestone 1 |
| Workspace behavior | Profile defaults, saved theme policy, safe profile changes | Milestone 1 |
| Automation | Readiness signal, run/cancellation policy, rule scope | Milestone 2 |
| Accounting | Recurrence/rates/reconciliation details | Milestone 3 |
| HRMS | Compatible source and installed app set | Milestone 4 |
| HR/payroll | Templates, stages, payroll/incentive policies | Milestones 4–5 |
| Integration accounts | Provider credentials, ownership, scope and data policy | Milestone 6 |
| Payment providers | Eligibility, country/bank capabilities | Later integrations |

Later-phase questions remain open until explicitly deferred by the user. Recommendation: approve the overall milestone order, settle Cloud/workspace inputs first, and schedule detailed downstream decisions before the relevant milestone. This plan does not authorize production deployment or mark outstanding details as resolved.


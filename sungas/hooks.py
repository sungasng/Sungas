from . import __version__ as app_version

app_name = "sungas"
app_title = "Sungas"
app_publisher = "Manqala"
app_description = "Bundled functionality for the Sungas Brand"
app_icon = "octicon octicon-file-directory"
app_email = "dev@manqala.com"
app_license = "Proprietary"

# Includes in <head>
# ------------------

# include js, css files in header of desk.html
# app_include_css = "/assets/sungas/css/sungas.css"
# Patch 0088: "How to" button on every screen that has a Sungas Academy lesson.
app_include_js = ["/assets/sungas/js/training_help.js"]

# include js, css files in header of web template
# web_include_css = "/assets/sungas/css/sungas.css"
# web_include_js = "/assets/sungas/js/sungas.js"

# include custom scss in every website theme (without file extension ".scss")
# website_theme_scss = "sungas/public/scss/website"

# include js, css files in header of web form
# webform_include_js = {"doctype": "public/js/doctype.js"}
# webform_include_css = {"doctype": "public/css/doctype.css"}

# include js in page
# page_js = {"page" : "public/js/file.js"}

# include js in doctype views
doctype_js = {
    "Repost Item Valuation": "public/js/repost_item_valuation.js",
    "Delivery Note": "public/js/delivery_note.js",
    "Delivery Trip": "public/js/delivery_trip.js",
    "POS Closing Shift": "public/js/pos_closing_shift.js",
    "Payroll Entry": "public/js/payroll_entry.js",
    # Patch 0030: pre-filled price template download
    "LPG Bulk Price Upload": "public/js/lpg_bulk_price_upload.js",
    # Patch 0032: customer group locked to the Commercial Desk
    "Customer": "public/js/customer.js",
    # Patch 0041: Plant Manager extends / refunds unfilled gas receipts
    "POS Invoice": "public/js/pos_invoice.js",
    # Patch 0065: own plant as source, no past dates
    "Daily Loading Schedule": "public/js/daily_loading_schedule.js",
}
# doctype_list_js = {"doctype" : "public/js/doctype_list.js"}
# doctype_tree_js = {"doctype" : "public/js/doctype_tree.js"}
# doctype_calendar_js = {"doctype" : "public/js/doctype_calendar.js"}

# Home Pages
# ----------

# application home page (will override Website Settings)
# home_page = "login"

# website user home page (by Role)
# role_home_page = {
# 	"Role": "home_page"
# }

# Generators
# ----------

# automatically create page for each record of this doctype
# website_generators = ["Web Page"]

# Installation
# ------------

# before_install = "sungas.install.before_install"
# after_install = "sungas.install.after_install"

# Wave D-4: ensure cash_variance_pending_account is wired after fixtures
# sync (Custom Fields are installed AFTER patches.txt runs, so we drive the
# seed via after_migrate to avoid a "field-doesn't-exist-yet" silent drop).
# The seed function is idempotent, so it's safe to re-run on every migrate.
after_migrate = [
    "sungas.patches.v1.seed_cash_variance_pending_account.execute",
    # Patch 0011b: ensure our canonical PR workflow is the only
    # active workflow on Purchase Receipt (defensive against the
    # stale DB workflow that outranked our fixture in 0011).
    "sungas.patches.v1.ensure_pr_workflow_active.execute",
    # Wave HF-1: early-warning that our governance fixtures actually
    # landed. Never throws -- just log_error if anything is missing so
    # that the next dev looking at Error Log sees the gap immediately.
    "sungas.utils.verify_governance_fixtures.run",
    # Patch 0020: role landing workspaces + module isolation.
    "sungas.workspaces.install",
    # Patch 0032: Commercial Desk role, customer fields, workflow emails.
    "sungas.commercial_desk.install",
    # Patch 0038: cylinder refill units, receipt + filler slip print format.
    "sungas.lpg_cylinders.install",
    "sungas.pos_sale_rules.install",
    # Patch 0041: gas fill status on receipts, LPG Filler role.
    "sungas.lpg_fill.install",
    # Patch 0043: blind count / recount fields on POS Closing Shift.
    "sungas.shift_controls.install",
    # Patch 0052: variance case time limits on the Close Policy page.
    "sungas.variance_case.install",
    # Patch 0057: stock tolerance, bulk flag, one plant setup per POS plant.
    "sungas.stock_check.install",
    # Patch 0058: 'Waiting on case' tag on trips.
    "sungas.overrides.trip_auto_close.install",
    # Patch 0044: alert approvers of closes already waiting.
    "sungas.overrides.closing_approval_alerts.ensure_perms",
    # Patch 0022: IFRS category defaults + backfill of blank items.
    "sungas.utils.ifrs_category.backfill",
    # Patch 0023: IOVC write-offs must post to an Expense account (8600), not 1609.
    "sungas.scheduled_jobs.variance_case_ageing.fix_iovc_writeoff_account",
    # Patch 0025: "No morning briefing" tick on User; service accounts ticked once.
    "sungas.scheduled_jobs.morning_briefing.ensure_skip_field",
    # Patch 0028: no automatic Item Price creation from typed rates.
    "sungas.overrides.price_edit_lock.ensure_no_auto_price_insert",
    # Patch 0096: Internal Control and the COO can read the payroll and draft slips they approve.
    "sungas.payroll.reviewer_access.ensure",
    "sungas.payroll.reviewer_access.ensure_resubmit_transition",
    # Patch 0097: payroll accounts untyped, 13th month -> 9107, loans -> 2605; cost centre follows Branch.
    "sungas.payroll.posting.ensure_tax_state_dimension",
    "sungas.payroll.posting.ensure_accounts",
    "sungas.payroll.posting.ensure_variable_components",
    "sungas.payroll.posting.align_cost_centres",
    # Patch 0088: Sungas Academy curriculum (only when the Frappe Learning app is installed).
    "sungas.training.build",
]

# Desk Notifications
# ------------------
# See frappe.core.notifications.get_notification_config

# notification_config = "sungas.notifications.get_notification_config"

# Permissions
# -----------
# Permissions evaluated in scripted ways

# permission_query_conditions = {
# 	"Event": "frappe.desk.doctype.event.event.get_permission_query_conditions",
permission_query_conditions = {
    "POS Opening Shift": "sungas.overrides.outlet_scope.pos_opening_shift_query",
    "POS Closing Shift": "sungas.overrides.outlet_scope.pos_closing_shift_query",
    "POS Invoice": "sungas.overrides.outlet_scope.pos_invoice_query",
    # Patch 0035: plant managers see only their own engagement plans.
    "Weekly Engagement Plan": "sungas.engagement.plan_query",
    # Patch 0045: a cashier sees only her own variance investigations.
    "POS Variance Investigation": "sungas.overrides.pvi_rules.pvi_query",
    # Patch 0071: a plant manager sees only variance cases of her own plant.
    "Inter-Outlet Variance Case": "sungas.overrides.case_scope.iovc_query",
    "Transit Loss Variance Case": "sungas.overrides.case_scope.tlvc_query",
    # Patch 0086: only HR sees other employees; everyone else sees only their own record.
    "Employee": "sungas.overrides.employee_scope.employee_query",
    # Patch 0087: a plant manager sees only her own plants' reconciliation cases and day closes.
    "Sungas Reconciliation Case": "sungas.overrides.case_scope.recon_case_query",
    "Sungas Plant Day Close": "sungas.overrides.case_scope.day_close_query",
}

has_permission = {
    "POS Opening Shift": "sungas.overrides.outlet_scope.pos_opening_shift_has_perm",
    "POS Closing Shift": "sungas.overrides.outlet_scope.pos_closing_shift_has_perm",
    "POS Invoice": "sungas.overrides.outlet_scope.pos_invoice_has_perm",
    "Weekly Engagement Plan": "sungas.engagement.plan_has_permission",
    "POS Variance Investigation": "sungas.overrides.pvi_rules.pvi_has_permission",
    "Inter-Outlet Variance Case": "sungas.overrides.case_scope.iovc_has_permission",
    "Transit Loss Variance Case": "sungas.overrides.case_scope.tlvc_has_permission",
    "Employee": "sungas.overrides.employee_scope.employee_has_permission",
    "Sungas Reconciliation Case": "sungas.overrides.case_scope.recon_case_has_permission",
    "Sungas Plant Day Close": "sungas.overrides.case_scope.day_close_has_permission",
}

# (commented stub below kept intentionally for reference)
# _permission_query_conditions = {
# }
#
# has_permission = {
# 	"Event": "frappe.desk.doctype.event.event.has_permission",
# }

# DocType Class
# ---------------
# Override standard doctype classes

override_doctype_class = {
    "File": "sungas.lms_access.SungasFile",
    "Customer": "sungas.overrides.customer.CustomerOverride",
    "POS Invoice": "sungas.overrides.pos_invoice.POSInvoiceOverride",
    # Patch 0094 -- draft slips made before approval don't block the COO's approval.
    "Payroll Entry": "sungas.overrides.payroll_entry.PayrollEntryOverride",
}

# Document Events
# ---------------
# Hook on document methods and events

doc_events = {
    # Patch 0109 -- slips only via the approved payroll; COO cancels slips and approves pay changes.
    "Salary Slip": {
        "before_submit": "sungas.payroll.controls.slip_before_submit",
        "before_cancel": "sungas.payroll.controls.slip_before_cancel",
    },
    "Salary Structure Assignment": {
        "before_submit": "sungas.payroll.controls.ssa_guard",
        "before_cancel": "sungas.payroll.controls.ssa_guard",
    },
    # Patch 0080 -- warn Finance when staff in a payroll share a mobile, NIN, BVN or bank account.
    "Payroll Entry": {
        "on_update": "sungas.payroll.duplicate_check.warn",
        "before_submit": "sungas.payroll.duplicate_check.warn",
    },
    # Patch 0064 -- an MR approved after submit goes on the source's Loading Schedule too.
    "Material Request": {
        "on_update_after_submit": "sungas.overrides.mr_attach.attach_after_update",
    },
    "Customer": {
        'validate': [
            'sungas.controllers.customer.validate_customer',
            # Patch 0032 -- group set by the Commercial Desk only; new customers Retail.
            'sungas.commercial_desk.enforce_customer_group',
        ],
        'on_update': 'sungas.commercial_desk.log_direct_change',
    },
    # Patch 0028 -- selling prices change only via approved PCR / Bulk Upload.
    "LPG Outlet Price Tier": {
        'validate': 'sungas.overrides.price_edit_lock.block_direct_edit',
        'on_trash': 'sungas.overrides.price_edit_lock.block_direct_edit',
        # Patch 0031 -- live price signal to open tills.
        'on_update': 'sungas.overrides.price_edit_lock.broadcast_price_change',
    },
    "Item Price": {
        'validate': 'sungas.overrides.price_edit_lock.block_direct_edit',
        'on_trash': 'sungas.overrides.price_edit_lock.block_direct_edit',
        # Patch 0031 -- live price signal to open tills.
        'on_update': 'sungas.overrides.price_edit_lock.broadcast_price_change',
    },
    # Patch 0030 -- approved regional / national price replaces plant prices below it.
    "LPG Bulk Price Upload": {
        'on_submit': 'sungas.overrides.price_cascade.on_bulk_approved',
    },
    "LPG Price Change Request": {
        'on_submit': 'sungas.overrides.price_cascade.on_pcr_approved',
    },
    "Item": {
        'autoname': 'sungas.controllers.item.item_name',
        'validate': [
            'sungas.overrides.item_pricing_gate.require_tier_before_enable',
            # Patch 0022 -- IFRS category on every Item.
            'sungas.utils.ifrs_category.validate_item',
        ],
    },
    "Sales Invoice": {
        'autoname': 'sungas.controllers.sales_invoice.autoname_sales_invoice',
        'before_print': 'sungas.lpg_cylinders.before_print',
        'on_submit': 'sungas.controllers.sales_invoice.validate_sales_invoice',
        # Patch 0025 -- hard zero-price block on till (is_pos) invoices.
        'validate': 'sungas.overrides.zero_price_guard.block_zero_price',
        'before_submit': [
            'sungas.overrides.returns_approval_gate.require_manager_for_return',
            'sungas.overrides.fraud_freeze_gate.block_bank_payments_when_outlet_frozen',
            # Patch 0067 -- unclosed till receipts count against stock.
            'sungas.stock_available.guard',
        ],
    },
    # Patch 0067 -- unclosed till receipts count against stock.
    "Delivery Note": {
        'before_submit': 'sungas.stock_available.guard',
    },
    "Journal Entry": {
        'on_submit': [
            'sungas.controllers.journal_entry.submit_journal_entry',
            # Patch 0043 -- Finance submitting the draft bank posting marks the lodgement Banked.
            'sungas.shift_controls.journal_submitted',
        ],
        # Patch 0016 -- cancelling a trip settlement JE re-opens the DLS.
        'on_cancel': [
            'sungas.overrides.haulage_costing.on_settlement_je_cancel',
            'sungas.shift_controls.journal_cancelled',
        ],
    },
    # Patch 0016 -- IAS 2 standard haulage on GIT -> outlet receipt legs.
    "Stock Entry": {
        'before_validate': 'sungas.overrides.haulage_costing.apply_standard_haulage',
        # Patch 0067 -- unclosed till receipts count against stock.
        'before_submit': [
            'sungas.stock_available.guard',
            # Patch 0090 -- only the receiving plant's managers (or HoO / COO) may Submit an inter-plant receipt.
            'sungas.transfer_alerts.check_receiver',
        ],
        # Patch 0019 -- a submitted receipt may complete its trip.
        'on_submit': [
            'sungas.overrides.trip_auto_close.on_stock_entry_submit',
            # Patch 0089 -- bell + email + WhatsApp: on the way (receiving plant) / received (sending plant).
            'sungas.transfer_alerts.on_submit',
        ],
    },
    "Daily Loading Schedule": {
        'validate': [
            'sungas.overrides.haulage_costing.validate_trip_haulage',
            # Patch 0065 -- own plant only, no past dates
            'sungas.overrides.dls_guard.validate',
        ],
        'on_update': 'sungas.overrides.trip_auto_close.on_dls_update',
    },
    # Patch 0057 -- plant readings compute tank kg; the Plant Manager confirms; day-close runs the stock check.
    "Sungas Plant Reading": {
        "validate": "sungas.stock_check.reading_validate",
        "before_submit": "sungas.stock_check.reading_before_submit",
        "on_submit": "sungas.stock_check.reading_on_submit",
    },
    "POS Closing Shift": {
        'validate': [
            'sungas.overrides.pos_closing_shift.compute_variance_severity',
            # Patch 0043 -- a recount on a big difference must name the witnessing Plant Manager.
            'sungas.shift_controls.validate_count',
            # Patch 0072 -- pending cancellation requests show on the close (do not block it).
            'sungas.receipt_cancel.closing_notice',
        ],
        'before_submit': [
            'sungas.overrides.pos_closing_shift.validate_variance',
            # Patch 0067 -- clear message + PM / Finance alert when stock cannot cover the day's sales.
            'sungas.stock_available.close_precheck',
        ],
        'on_submit': [
            'sungas.overrides.pos_closing_shift.post_variance_journal',
            # Patch 0043 -- draft Cash Lodgement for the Plant Manager.
            'sungas.shift_controls.create_lodgement',
        ],
    },
    "POS Invoice": {
        'before_insert': 'sungas.overrides.pos_invoice_seal.block_sale_on_sealed_shift',
        # Patch 0039 -- receipt ORIGINAL / DUPLICATE counted before rendering (print templates are read-only).
        'before_print': 'sungas.lpg_cylinders.before_print',
        # Patch 0025 -- hard zero-price block at the till.
        'validate': [
            'sungas.overrides.pos_invoice_seal.block_sale_on_sealed_shift',
            'sungas.overrides.zero_price_guard.block_zero_price',
        ],
        # Patch 0040/0041 -- no Bulk customers / Equipment at the till; checked before pricing so the
        # cashier sees the real reason (not "no tier" / "zero price").
        'before_validate': [
            'sungas.pos_sale_rules.validate',
        ],
        'before_submit': [
            # Patch 0040 -- no part payment / credit sale at the till.
            'sungas.pos_sale_rules.before_submit',
            # Patch 0038 -- whole cylinders; kg lines say which cylinder (POS only; drafts / holds may be incomplete).
            'sungas.lpg_cylinders.validate_lines',
            'sungas.overrides.returns_approval_gate.require_manager_for_return',
            'sungas.overrides.fraud_freeze_gate.block_bank_payments_when_outlet_frozen',
        ],
        # Patch 0041 -- LPG receipts start "Awaiting Fill"; a refund closes the original.
        'on_submit': 'sungas.lpg_fill.on_submit',
    },
    "POS Opening Shift": {
        # Wave B-11: Cashier Lockout on Unresolved Variance.
        'before_insert': 'sungas.overrides.cashier_variance_lockout.enforce_cashier_variance_lockout',
    },
    "Purchase Receipt": {
        # Patch 0021 -- IAS 2 supplier inbound freight.
        'validate': 'sungas.overrides.inbound_freight.validate_inbound_freight',
        'before_cancel': 'sungas.overrides.inbound_freight.before_cancel_inbound_freight',
        'on_submit': [
            'sungas.overrides.inbound_freight.on_submit_inbound_freight',
            'sungas.overrides.receipt_trigger_review.review_on_receipt_submit',
            'sungas.overrides.pr_auto_draft_se.spawn_git_to_plant_se',
        ],
    },
    # Wave P-1: LPG + Non-LPG PO Approval Matrix.
    "Purchase Order": {
        'validate': 'sungas.overrides.purchase_order_matrix.classify_tier',
        'before_submit': 'sungas.overrides.purchase_order_matrix.enforce_tier_approvals',
        # Patch 0032 -- bell + email + WhatsApp to each missing approver.
        'on_update': 'sungas.overrides.po_approval_alerts.notify_po_approvers',
    },
    # Patch 0013 (A) -- Transit Loss Write-Off HoF Gate: notify HoF when a
    # case flips to resolution=Written Off and is still unsigned.
    "Transit Loss Variance Case": {
        # Patch 0024 -- cases are opened by the outlet-receipt automation only.
        'before_insert': 'sungas.overrides.transit_loss_guard.require_system_opened',
        'on_update': 'sungas.overrides.transit_loss_hof_notify.notify_hof_on_writeoff_pending',
        # Patch 0058 -- an approved / cancelled case lets its trip close itself.
        'on_submit': 'sungas.overrides.trip_auto_close.on_case_closed',
        'on_cancel': 'sungas.overrides.trip_auto_close.on_case_closed',
    },
    "Inter-Outlet Variance Case": {
        # Patch 0061 -- Driver / Hauler Liable take the driver / hauler from the trip.
        'validate': 'sungas.overrides.iovc_party.fill_from_trip',
        'on_submit': 'sungas.overrides.trip_auto_close.on_case_closed',
        'on_cancel': 'sungas.overrides.trip_auto_close.on_case_closed',
    },
    # Patch 0020 -- role landing workspace + sidebar module isolation.
    "User": {
        'validate': 'sungas.workspaces.apply_to_user',
    },
    # Patch 0018 -- in-app bell alerts.
    "ToDo": {
        'after_insert': 'sungas.utils.bell.on_todo_insert',
    },
    "*": {
        'on_update': 'sungas.utils.bell.on_workflow_change',
        'on_submit': 'sungas.utils.bell.on_workflow_change',
        'on_update_after_submit': 'sungas.utils.bell.on_workflow_change',
        'on_cancel': 'sungas.utils.bell.on_workflow_change',
    },
}

# Scheduled Tasks
# ---------------

scheduler_events = {
    "daily": [
        # Patch 0057 -- re-run yesterday's stock checks (late readings, back-dated entries).
        "sungas.stock_check.daily",
        # Patch 0023 -- open TLVC / IOVC older than 13 days -> HoO + HoF.
        "sungas.scheduled_jobs.variance_case_ageing.run",
        "sungas.scheduled_jobs.event_digest.send_event_digest",
        # Patch 0013 (B) -- Governance fixture drift audit. Compares each
        # git-tracked fixture against a fresh DB export and logs any
        # mismatch (plus ToDos the System Manager). Read-only -- never
        # fixes drift, only reports it.
        "sungas.scheduled_jobs.fixture_drift_audit.run",
        # Patch 0041 -- unfilled receipts past 7 days expire -> Plant Manager; +2 days -> Heads + Internal Control.
        "sungas.lpg_fill.sweep",
        # Patch 0043 -- cash not lodged by next working day -> PM; +1 -> Heads + IC; bank match > 3 days -> Finance.
        "sungas.shift_controls.sweep",
        # Patch 0045 -- cashier statement reminders (24 h) / PM may record unavailable (48 h).
        # Patch 0072 -- receipt cancellations by cashier, sent on the weekly review day (Sungas Close Policy).
        "sungas.receipt_cancel.weekly_report",
        # Patch 0084 -- re-match the last 10 days (R1-R4), open / clear cases, escalate overdue ones.
        "sungas.recon_match.daily",
    ],
    # Wave P-2: GIT Ageing. Hourly. Opens ToDo on Draft Material Receipt
    # SEs that have been sitting in GIT past Sungas Procurement Policy
    # git_stale_hours (default 72). Idempotent via existing-Open-ToDo
    # check so re-runs are safe.
    "hourly": [
        # Patch 0090 -- inter-plant receipt past the SLA -> Plant Manager; past 2x SLA -> Head of Operations.
        "sungas.transfer_alerts.overdue_receipts",
        # Patch 0052 -- variance case past its time limit -> reminder + next person up.
        "sungas.variance_case.nudge",
        # Patch 0058 -- open variance cases digest at the hour set on Sungas Close Policy (default 08:00 site time).
        "sungas.variance_case.digest_tick",
        # Patch 0057 -- missing plant readings (09:00 day-open / 22:00 day-close) -> Plant Manager.
        "sungas.stock_check.hourly",
        # Patch 0072 -- cancellation request pending past the Finance response time -> deputy + Head of Finance.
        "sungas.receipt_cancel.sweep_pending",
        "sungas.scheduled_jobs.git_ageing.run",
        # Patch 0019 -- close reconciled trips, flag trips open > 24h to HoO.
        "sungas.overrides.trip_auto_close.sweep",
    ],
    # Wave D-2: Open Shift Age escalation. Runs 07:00 UTC = 08:00 WAT (before
    # shop open) so it never overlaps with POS load. Single indexed query per
    # day, idempotent via escalation_level_sent on POS Opening Shift.
    "monthly": [
        # Patch 0021 -- draft own-truck freight true-up for last month.
        "sungas.overrides.inbound_freight.month_end_fleet_true_up",
        # Patch 0041 -- paid-not-filled LPG moved to customer deposits at month end (auto-reversed on the 1st).
        "sungas.lpg_fill.month_end_reclass",
    ],
    "cron": {
        # Patch 0095 -- on the 20th, next month's Leave Allowance list to HR.
        "0 8 20 * *": ["sungas.sungas.report.leave_allowance_due.leave_allowance_due.notify_hr"],
        "0 7 * * *": [
            "sungas.scheduled_jobs.shift_age_escalation.run",
            # Patch 0024 -- 7 AM manager morning briefing (bell + email).
            "sungas.scheduled_jobs.morning_briefing.run",
        ],
        # Patch 0032 -- Commercial Desk: hourly 48 h nudge, Monday digest.
        "15 * * * *": ["sungas.commercial_desk.escalate_overdue"],
        "30 7 * * 1": ["sungas.commercial_desk.weekly_digest"],
        # Patch 0085 -- reconciliation Monday pack to Head of Finance, Treasury desk, Internal Control.
        "0 8 * * 1": ["sungas.recon_pack.send_pack"],
        # Patch 0087 -- plant day close reminder + statement import alert (11:00), missing closes to Finance (15:00).
        "0 11 * * *": ["sungas.recon_close.remind", "sungas.recon_close.check_imports"],
        "0 15 * * *": ["sungas.recon_close.escalate_missing"],
        # Patch 0087c -- bank statement e-mails imported by themselves
        "*/15 * * * *": ["sungas.recon_mail.pick_up"],
        # Patch 0087d -- bank payments not yet posted in ERPNext, to Accounts before they become R7 cases
        "0 12 * * *": ["sungas.recon_accounts.payment_nudge"],
        # Patch 0034 -- Tuesday 23:00 behind-target nudge (owners + desk portfolio view).
        "0 23 * * 2": ["sungas.commercial_desk.target_nudge"],
        # Patch 0035 -- engagement plan deadlines (configurable in Sungas Engagement Settings).
        "0 * * * *": ["sungas.engagement.tick"],
        # Wave B-11: Monthly Escalation Digest. Runs 09:00 UTC on the 1st of
        # every month — emails HOD Ops + HOD Finance a summary of the prior
        # month's D-2/D-3 escalations + current backlog snapshot.
        "0 9 1 * *": [
            "sungas.scheduled_jobs.monthly_escalation_digest.run",
        ],
    },
}

# Testing
# -------

# before_tests = "sungas.install.before_tests"

# Overriding Methods
# ------------------------------
#
override_whitelisted_methods = {
    "erpnext.accounts.doctype.pos_invoice.pos_invoice.get_stock_availability": "sungas.overrides.pos_invoice.get_stock_availability",
    "posawesome.posawesome.doctype.pos_closing_shift.pos_closing_shift.submit_closing_shift": "sungas.overrides.pos_closing_shift_api.submit_closing_shift",
}
#
# each overriding function accepts a `data` argument;
# generated from the base implementation of the doctype dashboard,
# along with any modifications made in other Frappe apps
# override_doctype_dashboards = {
# 	"Task": "sungas.task.get_dashboard_data"
# }

# exempt linked doctypes from being automatically cancelled
#
# auto_cancel_exempted_doctypes = ["Auto Repeat"]


# User Data Protection
# --------------------

user_data_fields = [
    {
        "doctype": "{doctype_1}",
        "filter_by": "{filter_by}",
        "redact_fields": ["{field_1}", "{field_2}"],
        "partial": 1,
    },
    {
        "doctype": "{doctype_2}",
        "filter_by": "{filter_by}",
        "partial": 1,
    },
    {
        "doctype": "{doctype_3}",
        "strict": False,
    },
    {
        "doctype": "{doctype_4}"
    }
]


# Authentication and authorization
# --------------------------------

# auth_hooks = [
# 	"sungas.auth.validate"
# ]

# Governance fixtures -- Patch 0027 aligned with live (live wins). Run
# `python3 scripts/build_patch_0027_align.py` (agent) or `bench export-fixtures --app sungas`.
# Governance fixtures -- Patch 0027 aligned with live (live wins). Run
# `python3 scripts/build_patch_0027_align.py` (agent) or `bench export-fixtures --app sungas`.
fixtures = [
    {
        "dt": "Custom Field",
        "or_filters": [
            [
                "dt",
                "in",
                [
                    "Company",
                    "Customer",
                    "Customer Asset Custody",
                    "Daily Loading Schedule",
                    "Employee Advance",
                    "Expense Claim",
                    "Inter-Outlet Standing Agreement",
                    "Inter-Outlet Variance Case",
                    "Item",
                    "Item Group",
                    "Journal Entry",
                    "Material Request",
                    "Payment Entry",
                    "POS Closing Shift",
                    "POS Invoice",
                    "POS Opening Shift",
                    "POS Profile",
                    "Purchase Invoice",
                    "Purchase Order",
                    "Purchase Receipt",
                    "Stock Entry",
                    "Sungas Close Policy",
                    "Sungas Procurement Policy",
                    "Transit Loss Variance Case",
                    "Warehouse"
                ]
            ],
            [
                "name",
                "in",
                [
                    "Bank-bank_category",
                    "Bank-nibss_code",
                    "Employee-custom_role_key",
                    "Employee-custom_role_key_col_break",
                    "Employee-custom_role_notes",
                    "Employee-eligible_for_13th_month",
                    "Employee-grade_level",
                    "Employee-hmo_column_break",
                    "Employee-hmo_coverage_type",
                    "Employee-hmo_monthly_premium_company_paid",
                    "Employee-hmo_monthly_topup_staff_paid",
                    "Employee-hmo_plan_name",
                    "Employee-hmo_section_break",
                    "Employee-lmd_role_section",
                    "Employee-rent_paid_annually",
                    "Employee-custom_rent_evidence_received",
                    "Employee-state_of_residence",
                    "Leave Application-workflow_state",
                    "Payroll Entry-workflow_state",
                    "Purchase Receipt Item-source_weighbridge_qty",
                    "Purchase Receipt Item-supplier_shortload_qty",
                    "Purchase Receipt Item-waybill_line_qty",
                    "Purchase Receipt Item-weighbridge_ticket_number",
                    "Sales Invoice-place_of_supply",
                    "Sales Order-custom_lmd_delivered_at",
                    "Sales Order-custom_lmd_order_code",
                    "Sales Order-custom_lmd_payment_status",
                    "Sales Order-custom_lmd_status",
                    "Sales Order-custom_lmd_track_url",
                    "Sales Order-custom_lmd_track_url_internal",
                    "Sales Order-lmd_column_break",
                    "Sales Order-lmd_section_break"
                ]
            ]
        ]
    },
    {
        "dt": "Custom DocPerm",
        "filters": [
            [
                "role",
                "in",
                [
                    "Academics User",
                    "Accounts Manager",
                    "Accounts User",
                    "Administrator",
                    "Agent",
                    "Agent Manager",
                    "All",
                    "Auditor",
                    "COO",
                    "Delivery Manager",
                    "Delivery User",
                    "Desk User",
                    "Employee",
                    "Employee Self Service",
                    "Expense Approver",
                    "Fleet Manager",
                    "Fulfillment User",
                    "HD Customer",
                    "HD Customer Manager",
                    "HR Manager",
                    "HR User",
                    "Inbox User",
                    "Internal Control",
                    "Item Manager",
                    "LPG Head of Finance",
                    "LPG Head of Operations",
                    "LPG Head of Sales",
                    "LPG POS User",
                    "LPG Plant Manager",
                    "Leave Approver",
                    "Maintenance Manager",
                    "Maintenance User",
                    "Manufacturing Manager",
                    "Manufacturing User",
                    "Projects Manager",
                    "Projects User",
                    "Purchase Manager",
                    "Purchase Master Manager",
                    "Purchase User",
                    "Quality Manager",
                    "Sales Manager",
                    "Sales Master Manager",
                    "Sales User",
                    "Stock Manager",
                    "Stock User",
                    "Support Team",
                    "System Manager",
                    "Website Manager"
                ]
            ],
            [
                "parent",
                "in",
                [
                    "Account",
                    "Activity Type",
                    "Additional Salary",
                    "Address",
                    "Assignment Rule",
                    "Attendance",
                    "Attendance Request",
                    "Bin",
                    "Branch",
                    "Comment",
                    "Communication",
                    "Company",
                    "Compensatory Leave Request",
                    "Contact",
                    "Cost Center",
                    "Country",
                    "Currency",
                    "Customer",
                    "Daily Loading Schedule",
                    "Delivery Trip",
                    "Department",
                    "Designation",
                    "DocType",
                    "Email Account",
                    "Email Template",
                    "Employee",
                    "Employee Advance",
                    "Employee Benefit Application",
                    "Employee Checkin",
                    "Employee Grade",
                    "Employee Grievance",
                    "Employee Health Insurance",
                    "Employee Referral",
                    "Employee Tax Exemption Category",
                    "Employee Tax Exemption Declaration",
                    "Employee Tax Exemption Proof Submission",
                    "Employee Tax Exemption Sub Category",
                    "Employment Type",
                    "Expense Claim",
                    "Expense Claim Type",
                    "File",
                    "Finance Book",
                    "Gender",
                    "Grievance Type",
                    "HD Ticket",
                    "Holiday List",
                    "Identification Document Type",
                    "Inter-Outlet Variance Case",
                    "Job Applicant",
                    "Journal Entry",
                    "LPG Outlet Price Tier",
                    "LPG Price Change Request",
                    "Leave Allocation",
                    "Leave Application",
                    "Leave Type",
                    "Letter Head",
                    "Mode of Payment",
                    "POS Closing Shift",
                    "POS Invoice",
                    "POS Opening Shift",
                    "Payment Terms Template",
                    "Payroll Entry",
                    "Payroll Period",
                    "Project",
                    "Purchase Order",
                    "Purchase Receipt",
                    "Purpose of Travel",
                    "Role",
                    "Salary Component",
                    "Salary Slip",
                    "Salary Structure",
                    "Salary Withholding",
                    "Sales Invoice",
                    "Salutation",
                    "Shift Request",
                    "Shift Type",
                    "Stock Entry",
                    "Sungas Region",
                    "Supplier",
                    "Supplier Depot Mapping",
                    "Task",
                    "Terms and Conditions",
                    "Timesheet",
                    "Training Event",
                    "Training Feedback",
                    "Training Program",
                    "Transit Loss Variance Case",
                    "Travel Request",
                    "User",
                    "User Invitation",
                    "Vehicle Log",
                    "Warehouse",
                    "Website Settings"
                ]
            ]
        ]
    },
    {
        "dt": "Property Setter",
        "or_filters": [
            [
                "doc_type",
                "in",
                [
                    "Company",
                    "Customer",
                    "Daily Loading Schedule",
                    "Item",
                    "Material Request",
                    "POS Closing Shift",
                    "POS Invoice",
                    "POS Opening Shift",
                    "POS Profile",
                    "Purchase Order",
                    "Purchase Receipt",
                    "Stock Entry",
                    "Inter-Outlet Variance Case",
                    "Transit Loss Variance Case"
                ]
            ],
            [
                "name",
                "in",
                [
                    "Budget-budget_against-options",
                    "Contact-main-search_fields",
                    "Destination Allocation-destination_outlet-ignore_user_permissions",
                    "LPG Outlet Price Tier-main-allow_import",
                    "Material Request Item-from_warehouse-ignore_user_permissions",
                    "Purchase Receipt Item-cost_center-default",
                    "Purchase Receipt Item-warehouse-default",
                    "Purchase Receipt Item-warehouse-read_only",
                    "Sales Invoice-tax_id-label",
                    "Stock Entry Detail-s_warehouse-ignore_user_permissions",
                    "Stock Entry Detail-t_warehouse-ignore_user_permissions"
                ]
            ]
        ]
    },
    {
        "dt": "Role",
        "filters": [
            [
                "name",
                "in",
                [
                    "Treasury and Plant Cash Control",
                    "LPG POS User",
                    "LPG Plant Manager",
                    "LPG Head of Operations",
                    "LPG Head of Finance",
                    "LPG Head of Sales",
                    "Accounts Manager",
                    "Purchase Manager",
                    "Sales User",
                    "Stock User",
                    "COO",
                    "Internal Control",
                    "LPG Deputy Head of Sales",
                    "LPG Head of HR",
                    "LPG Sales Executive"
                ]
            ]
        ]
    },
    {
        "dt": "Client Script",
        "filters": [
            [
                "name",
                "in",
                [
                    "Inter-Outlet Variance Auto-Calc",
                    "PR Discharge Dashboard",
                    "PR Get-Items Remaining Qty Hint",
                    "PR Hide Close Menu",
                    "PR User Stamps on Workflow",
                    "PR Variance Auto-Calc",
                    "PR Weighbridge Live Preview",
                    "Sungas - Cashier Customer Restrictions",
                    "Sungas DLS — Drop Table Guards",
                    "Sungas MR — Client Enhancements",
                    "Sungas SE — Material Transfer Auto-populate",
                    "PR - GIT Suppliers Cost Center Auto-populate",
                    "Transit Loss HoF Write-Off UI",
                    "PO Approval Matrix UI",
                    "IOVC HoF Write-Off Gate UI",
                    "DLS Force Close Trip UI",
                    "DLS Haulage Costing UI",
                    "SE Auto-Fill From User And PR"
                ]
            ]
        ]
    },
    {
        "dt": "Dashboard",
        "filters": [
            [
                "name",
                "in",
                [
                    "Transit Loss"
                ]
            ]
        ]
    },
    {
        "dt": "Dashboard Chart",
        "filters": [
            [
                "name",
                "in",
                [
                    "Transit Loss by Hauler (90d)",
                    "Transit Loss by Outlet (90d)",
                    "Transit Loss by In-House Driver (90d)",
                    "Transit Loss Trend (12mo)",
                    "Held Qty per Supplier",
                    "Sungas Ops · Tank Volume by Outlet"
                ]
            ]
        ]
    },
    {
        "dt": "Number Card",
        "filters": [
            [
                "name",
                "in",
                [
                    "Transit Loss — Open Cases (90d)",
                    "Transit Loss — Hauler Liable (90d)",
                    "Transit Loss — Written Off (90d)",
                    "LPG in Supplier GIT (kg)",
                    "Oldest Supplier-Held PR (days)",
                    "Total Supplier-Held Qty (kg)",
                    "Sungas Ops · Draft Loading Schedules",
                    "Sungas Ops · Emergency Overrides This Month",
                    "Sungas Ops · GIT Inter-Outlet",
                    "Sungas Ops · GIT Supplier to Outlet",
                    "Sungas Ops · Network Tank Volume",
                    "Sungas Ops · LPG Available Now",
                    "Sungas Ops · Open TLVC",
                    "Sungas Ops · Pending HoO Approvals",
                    "Sungas Ops · Post-Hoc Pending",
                    "Sungas Ops · Today's Dispatched",
                    "Sungas Ops · Trucks Pending Assignment"
                ]
            ]
        ]
    },
    {
        "dt": "Report",
        "filters": [
            [
                "name",
                "in",
                [
                    "Transit Loss Recovery Aging",
                    "IFRS Stock Classification",
                    "Inter-Outlet Transit Aging",
                    "PR Discharge Reconciliation"
                ]
            ]
        ]
    },
    {
        "dt": "Server Script",
        "filters": [
            [
                "name",
                "in",
                [
                    "Sungas POS Close · variance_amount Backfill",
                    "Sungas POS Close · Block-Tier Auto-Route",
                    "Sungas - Block Customer Edits By Cashier",
                    "Sungas - Force Retail Group On Customer Insert",
                    "Sungas SE — Material Receipt Guard",
                    "Sungas SE — Auto Accounting Dimensions",
                    "Sungas SE — Row-Level Permission (PM outlet scope)",
                    "SE Inter-Outlet SoD Guard",
                    "SE Inter-Outlet SoD Guard V2",
                    "SE Single-Drop Spawn",
                    "SE Multi-Drop Spawn",
                    "SE Sync PR Discharge Totals",
                    "SE Sync PR Discharge Totals On Cancel",
                    "MR Auto-Approve Rules",
                    "MR Attach To Loading Schedule",
                    "Sungas MR — Auto Status On Receipt",
                    "Sungas MR — Share With Source PM",
                    "Sungas MR — Auto Accounting Dimensions",
                    "Sungas MR — Row-Level Permission (PM outlet scope)",
                    "Sungas DLS — Drop Integrity Guard",
                    "Sungas DLS — Row-Level Permission (PM outlet scope)",
                    "DLS Dispatch → Outward SE Spawn",
                    "LS Capacity Check",
                    "LS Truck-Return Guard",
                    "Outlet SE Open Transit Loss Case",
                    "Transit Loss Case Resolve",
                    "Inter-Outlet Open Variance Case on Receipt",
                    "Inter-Outlet Variance Case Resolve",
                    "Inter-Outlet Variance Enforce",
                    "Inter-Outlet Auto-Receipt and Notify",
                    "Inter-Outlet Clear COGS Expense",
                    "SE Transit Posting-Time Collision Guard",
                    "IOVC Workflow Auto-Stamp Sign-Offs",
                    "GIT Aged Stock Daily Alert",
                    "LMD MR Append Note",
                    "LMD MR Approve",
                    "LMD MR PostHoc Signoff",
                    "LMD MR Reject",
                    "LMD SE Confirm Receipt",
                    "lmd_designation_role_sync",
                    "PR Auto-Route to Supplier GIT",
                    "PR Auto-Spawn Outlet Receipt SE",
                    "PR Close Reconcile",
                    "PR Guard Qty From Plant Manager Edit",
                    "PR Notify On Submit",
                    "PR Validate Final Destination",
                    "PR Weighbridge Auto-Reconcile",
                    "TLVC Auto-Sign HOD Ops"
                ]
            ]
        ]
    },
    {
        "dt": "Workflow",
        "filters": [
            [
                "name",
                "in",
                [
                    "Sungas Purchase Receipt Approval",
                    "Sungas Inter-Outlet Variance Approval",
                    "LPG Bulk Price Upload Approval",
                    "LPG Price Change Approval",
                    "Sungas Expense Claim Approval",
                    "Sungas Leave Approval",
                    "Sungas Payroll Approval",
                    "Sungas TLVC Approval"
                ]
            ]
        ]
    },
    {
        "dt": "Workflow State",
        "filters": [
            [
                "name",
                "in",
                [
                    "Draft",
                    "Pending Plant Manager",
                    "Pending HOD Operations",
                    "Pending HOD Finance",
                    "Pending COO",
                    "Approved",
                    "Rejected",
                    "HoO Approved",
                    "Submitted",
                    "Under Investigation",
                    "Pending HoF Approval",
                    "COO Review",
                    "HOD Ops Signed",
                    "HR Manager Review",
                    "Head of Finance Review",
                    "Internal Control Review",
                    "Line Manager Review",
                    "Pending Head of Finance",
                    "Pending Head of Sales"
                ]
            ]
        ]
    },
    {
        "dt": "Workflow Action Master",
        "filters": [
            [
                "name",
                "in",
                [
                    "Submit for Approval",
                    "Approve",
                    "Escalate to Finance",
                    "Reject",
                    "Reopen",
                    "Submit to Finance",
                    "Start Investigation",
                    "Request HoF Write-Off Approval",
                    "Approve & Submit",
                    "Forward to COO",
                    "Forward to HR",
                    "Forward to Head of Finance",
                    "Forward to Internal Control",
                    "HOD Ops Sign-off",
                    "Reject with Query",
                    "Resume Investigation",
                    "Submit"
                ]
            ]
        ]
    },
    {
        "dt": "Role Profile",
        "filters": [
            [
                "name",
                "in",
                [
                    "LPG Head of Finance",
                    "LPG Head of Sales",
                    "LPG Plant Manager",
                    "LPG POS User"
                ]
            ]
        ]
    },
    {
        "dt": "Print Format",
        "filters": [
            [
                "name",
                "in",
                [
                    "NTAA 2025 - Sungas SI",
                    "Sungas Payslip",
                    "Sungas Thermal 58mm"
                ]
            ]
        ]
    },
    {
        "dt": "DocType",
        "filters": [
            [
                "custom",
                "=",
                1
            ]
        ]
    }
]


# Patch 0038 -- receipt print helpers (Sungas LPG Receipt print format).
jinja = {
    "methods": [
        "sungas.lpg_cylinders.receipt_copy",
        "sungas.lpg_cylinders.receipt_lines",
        "sungas.lpg_cylinders.customer_info",
        "sungas.lpg_cylinders.lpg_kg",
        "sungas.lpg_cylinders.cash_rounding",
    ],
}

"""Patch 0076: remove policy settings nothing reads (see Operations Manual Part H)."""
import frappe

CUSTOM = {
    "Sungas Close Policy": ("require_coo_on_critical", "variance_sla_section", "variance_sla_enabled",
                            "variance_sla_hours", "variance_sla_breach_hours"),
    "Company": ("truck_roll_hour", "escalation_after_minutes"),
}
SINGLE = {
    "Sungas Close Policy": ("overage_income_account", "stale_overage_days", "max_shift_age_hours"),
    "Sungas Pricing Policy": ("bulk_upload_change_block_pct", "require_consultation_record", "margin_band_min_pct",
                              "margin_band_max_pct", "margin_check_enabled", "lpg_pcr_sla_minutes",
                              "lpg_trading_hours_start", "lpg_trading_hours_end", "market_log_capture_count_per_day"),
    "Sungas Procurement Policy": ("pr_variance_threshold_pct",),
    "Sungas Settings": ("default_pick_up_item", "default_pick_up_item_name"),
}


def execute():
    for dt, names in CUSTOM.items():
        for fn in names:
            cf = frappe.db.get_value("Custom Field", {"dt": dt, "fieldname": fn})
            if cf:
                frappe.delete_doc("Custom Field", cf, ignore_permissions=True, force=True)
            if dt == "Sungas Close Policy":
                frappe.db.delete("Singles", {"doctype": dt, "field": fn})
    for dt, names in SINGLE.items():
        frappe.db.delete("Singles", {"doctype": dt, "field": ("in", names)})
    for dt, names in {**CUSTOM, **SINGLE}.items():
        frappe.db.delete("Property Setter", {"doc_type": dt, "field_name": ("in", names)})
    frappe.clear_cache()

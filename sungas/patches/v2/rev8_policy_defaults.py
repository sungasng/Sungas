"""Patch 0074: Close Policy fields added in 0072/0073 got 0 on the existing record instead of their defaults."""
import frappe


def execute():
    for field, value in (("max_cash_held", 50000), ("slip_resubmit_working_days", 1)):
        if not frappe.db.get_single_value("Sungas Close Policy", field):
            frappe.db.set_single_value("Sungas Close Policy", field, value)
    if not frappe.db.get_single_value("Sungas Close Policy", "weekly_review_day"):
        frappe.db.set_single_value("Sungas Close Policy", "weekly_review_day", "Monday")

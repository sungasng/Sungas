"""Patch 0085 (reconciliation Stage 4): Reconciliation Daily dashboard, Legacy Account Use report, Monday pack."""
import frappe


def execute():
    for r in ("reconciliation_daily", "legacy_account_use"):
        frappe.reload_doc("sungas", "report", r)

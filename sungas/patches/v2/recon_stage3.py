"""Patch 0084 (reconciliation Stage 3): cases, provider refunds, R2-R4 matching, Unknown Codes report."""
import frappe


def execute():
    for dt in ("sungas_reconciliation_case", "sungas_provider_refund", "sungas_bank_event", "sungas_payment_provider"):
        frappe.reload_doc("sungas", "doctype", dt)
    frappe.reload_doc("sungas", "report", "codes_not_in_register")

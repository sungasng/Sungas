"""Patch 0079: last test-era items on 'Waiting for My Approval' (user confirmed 11 Dec 2026).
PCR-0075 (its approval links blocked deletion) and Bank Deposit BD-26-00001 (cancel failed on its draft journal)."""
import frappe


def execute():
    if frappe.db.exists("LPG Price Change Request", "PCR-0075"):
        frappe.db.delete("Sungas Approval Link", {"ref_doctype": "LPG Price Change Request", "ref_name": "PCR-0075"})
        frappe.delete_doc("LPG Price Change Request", "PCR-0075", ignore_permissions=True, force=True)
    if frappe.db.get_value("Sungas Bank Deposit", "BD-26-00001", "docstatus") == 1:
        doc = frappe.get_doc("Sungas Bank Deposit", "BD-26-00001")
        doc.flags.ignore_permissions = True
        doc.cancel()

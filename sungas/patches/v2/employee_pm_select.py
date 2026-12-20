"""Patch 0086: Plant Managers may pick an employee by name in a dropdown (select only, no read)."""
import frappe


def execute():
    row = frappe.db.get_value("Custom DocPerm", {"parent": "Employee", "role": "LPG Plant Manager", "permlevel": 0}, "name")
    if row:
        frappe.db.set_value("Custom DocPerm", row, {"select": 1, "read": 0, "write": 0, "export": 0, "report": 0})
    else:
        frappe.get_doc({"doctype": "Custom DocPerm", "parent": "Employee", "parenttype": "DocType",
                        "parentfield": "permissions", "role": "LPG Plant Manager", "permlevel": 0,
                        "select": 1, "read": 0}).insert(ignore_permissions=True)
    frappe.clear_cache(doctype="Employee")

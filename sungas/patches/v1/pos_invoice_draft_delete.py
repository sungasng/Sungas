"""Patch 0070 -- draft POS Invoices can be deleted by System Manager, LPG Head of Finance, Accounts Manager and
LPG Plant Manager. Applied live by API on 3 Dec 2026; this keeps every site the same. ERPNext never deletes a
submitted invoice (cancel first), so this only reaches drafts and cancelled documents."""

import frappe

ROLES = ("System Manager", "LPG Head of Finance", "Accounts Manager", "LPG Plant Manager")


def execute():
    for role in ROLES:
        name = frappe.db.get_value("Custom DocPerm", {"parent": "POS Invoice", "role": role, "permlevel": 0}, "name")
        if name:
            frappe.db.set_value("Custom DocPerm", name, "delete", 1, update_modified=False)
        elif frappe.db.exists("Role", role):
            frappe.get_doc({"doctype": "Custom DocPerm", "parent": "POS Invoice", "parenttype": "DocType",
                            "parentfield": "permissions", "role": role, "permlevel": 0,
                            "read": 1, "delete": 1}).insert(ignore_permissions=True)
    frappe.clear_cache(doctype="POS Invoice")

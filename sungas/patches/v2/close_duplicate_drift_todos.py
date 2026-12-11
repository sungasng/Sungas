"""Patch 0077: the nightly drift check opened a new ToDo every night (its 'already open' test never matched).
Keep the newest open drift ToDo per person, close the rest."""
import frappe


def execute():
    rows = frappe.get_all("ToDo", filters={"status": "Open", "description": ("like", "%FIXTURE DRIFT%")},
                          fields=["name", "allocated_to"], order_by="creation desc")
    kept = set()
    for r in rows:
        if r.allocated_to in kept:
            frappe.db.set_value("ToDo", r.name, "status", "Closed", update_modified=False)
        else:
            kept.add(r.allocated_to)
    _plant_manager_employee_select()


def _plant_manager_employee_select():
    # 0065 gave Plant Managers select-only on Employee (pick the driver on a Loading Schedule); it is missing live.
    if not frappe.db.exists("Custom DocPerm", {"parent": "Employee", "role": "LPG Plant Manager", "permlevel": 0}):
        frappe.get_doc({"doctype": "Custom DocPerm", "parent": "Employee", "parenttype": "DocType",
                        "parentfield": "permissions", "role": "LPG Plant Manager", "permlevel": 0,
                        "select": 1}).insert(ignore_permissions=True)
        frappe.clear_cache(doctype="Employee")

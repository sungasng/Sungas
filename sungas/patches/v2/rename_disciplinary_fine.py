"""Patch 0113: the payslip shows "Other Deductions" instead of "Disciplinary Fine" (still posts to 7207 Staff Fines and
Penalties). Renaming carries every Additional Salary, salary slip and structure line with it."""
import frappe

OLD, NEW = "Disciplinary Fine", "Other Deductions"


def execute():
    if not frappe.db.exists("Salary Component", OLD) or frappe.db.exists("Salary Component", NEW):
        return
    frappe.rename_doc("Salary Component", OLD, NEW, force=True)
    frappe.db.set_value("Salary Component", NEW, {"salary_component": NEW, "salary_component_abbr": "OTHD",
                        "description": "Patch 0113 (was Disciplinary Fine): entered by HR as Additional Salary; "
                                       "posts to 7207 Staff Fines and Penalties."}, update_modified=False)

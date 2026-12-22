"""Patch 0093b: Leave Allowance follows the staff handbook -- paid in the anniversary month once a full year
is completed in that month. The old check (365 days by the 1st of the month) skipped the first anniversary of
anyone who joined after the 1st. Same-month is already required, so 'one calendar year later' is the test."""
import re

import frappe

OLD = re.compile(r"(\(getdate\(start_date\)\s*-\s*getdate\(date_of_joining\)\)\.days|date_diff\(\s*start_date\s*,\s*date_of_joining\s*\))\s*>=\s*365")
NEW = "getdate(start_date).year - getdate(date_of_joining).year >= 1"


def fix(text: str) -> str:
    return OLD.sub(NEW, text or "")


def execute():
    for row in frappe.get_all("Salary Detail", filters={"parenttype": "Salary Structure", "salary_component": "Leave Allowance"},
                              fields=["name", "parent", "formula", "condition"]):
        upd = {k: fix(row[k]) for k in ("formula", "condition") if row[k] and fix(row[k]) != row[k]}
        if not upd:
            continue
        frappe.db.set_value("Salary Detail", row.name, upd, update_modified=False)
        frappe.get_doc({"doctype": "Comment", "comment_type": "Info", "reference_doctype": "Salary Structure",
                        "reference_name": row.parent,
                        "content": "Patch 0093b: Leave Allowance now paid in the first anniversary month too "
                                   "(staff handbook: 'paid in the month of the employee's anniversary start date')."
                        }).insert(ignore_permissions=True)

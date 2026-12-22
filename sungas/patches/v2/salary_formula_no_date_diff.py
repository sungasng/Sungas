"""Patch 0093: salary structure formulas may only use HRMS's allowed functions; date_diff is not one of them.
Rewrites date_diff(a, b) as (getdate(a) - getdate(b)).days in every Salary Structure row (formula and condition).
The structures are submitted, so the rows are updated in place; existing salary slips are untouched."""
import re

import frappe

DATE_DIFF = re.compile(r"date_diff\(\s*([^,()]+?)\s*,\s*([^,()]+?)\s*\)")


def fix(text: str) -> str:
    return DATE_DIFF.sub(r"(getdate(\1) - getdate(\2)).days", text or "")


def execute():
    for row in frappe.get_all("Salary Detail", filters={"parenttype": "Salary Structure"},
                              or_filters={"formula": ["like", "%date_diff(%"], "condition": ["like", "%date_diff(%"]},
                              fields=["name", "parent", "salary_component", "formula", "condition"]):
        upd = {k: fix(row[k]) for k in ("formula", "condition") if row[k] and "date_diff(" in row[k]}
        frappe.db.set_value("Salary Detail", row.name, upd, update_modified=False)
        frappe.get_doc({"doctype": "Comment", "comment_type": "Info", "reference_doctype": "Salary Structure",
                        "reference_name": row.parent,
                        "content": f"Patch 0093: {row.salary_component} formula rewritten without date_diff "
                                   "(not allowed in salary formulas)."}).insert(ignore_permissions=True)

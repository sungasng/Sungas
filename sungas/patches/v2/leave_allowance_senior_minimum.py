"""Patch 0093c: senior staff handbook -- Leave Allowance is N27,000 or 10% of annual basic, whichever is higher.
Senior staff = grades G1-G3 (HR decision 22 Dec 2026). Junior staff (G4-G7) stay at 10%.
HRMS salary formulas have no max(), so the minimum is written as a condition."""
import frappe

SENIOR = "('G1', 'G2', 'G3')"
MINIMUM = 27000
OLD = "(0.10 * base * 12) if"
NEW = (f"({MINIMUM} if (grade_level in {SENIOR} and 0.10 * base * 12 < {MINIMUM}) else 0.10 * base * 12) if")


def fix(text: str) -> str:
    return (text or "").replace(OLD, NEW, 1) if NEW not in (text or "") else text


def execute():
    for row in frappe.get_all("Salary Detail", filters={"parenttype": "Salary Structure", "salary_component": "Leave Allowance"},
                              fields=["name", "parent", "formula"]):
        new = fix(row.formula)
        if new == row.formula:
            continue
        frappe.db.set_value("Salary Detail", row.name, "formula", new, update_modified=False)
        frappe.get_doc({"doctype": "Comment", "comment_type": "Info", "reference_doctype": "Salary Structure",
                        "reference_name": row.parent,
                        "content": "Patch 0093c: Leave Allowance minimum N27,000 for senior staff (G1-G3), per the "
                                   "senior staff handbook."}).insert(ignore_permissions=True)

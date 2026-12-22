"""Patch 0097: both staff handbooks -- Leave Allowance is 10% of annual BASIC salary (basic = 40% of monthly pay,
as the Basic Pay component). The formula used total monthly pay, so every allowance was 2.5 times too high."""
import frappe

OLD = "0.10 * base * 12"
NEW = "0.10 * base * 0.40 * 12"


def fix(text: str) -> str:
    return (text or "").replace(OLD, NEW) if NEW not in (text or "") else text


def execute():
    for row in frappe.get_all("Salary Detail", filters={"parenttype": "Salary Structure", "salary_component": "Leave Allowance"},
                              fields=["name", "parent", "formula"]):
        new = fix(row.formula)
        if new == row.formula:
            continue
        frappe.db.set_value("Salary Detail", row.name, "formula", new, update_modified=False)
        frappe.get_doc({"doctype": "Comment", "comment_type": "Info", "reference_doctype": "Salary Structure",
                        "reference_name": row.parent,
                        "content": "Patch 0097: Leave Allowance on annual basic (base x 0.40), per both staff handbooks."
                        }).insert(ignore_permissions=True)
    frappe.clear_cache()

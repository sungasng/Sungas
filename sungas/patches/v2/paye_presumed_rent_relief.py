"""Patch 0110: Sungas policy -- the maximum N500,000 rent relief is presumed for every staff member until HR records
rent evidence (Employee.custom_rent_evidence_received); then relief is 20% of declared rent, capped at N500,000.
No minimum tax (NTA 2025)."""
import frappe

OLD = "((0.20 * (rent_paid_annually or 0)) if (rent_paid_annually or 0) < 2500000 else 500000)"
NEW = ("((((0.20 * (rent_paid_annually or 0)) if (rent_paid_annually or 0) < 2500000 else 500000) "
       "if custom_rent_evidence_received else 500000))")


def fix(text: str) -> str:
    return (text or "").replace(OLD, NEW) if NEW not in (text or "") else text


def execute():
    for row in frappe.get_all("Salary Detail", filters={"parenttype": "Salary Structure", "salary_component": "PAYE"},
                              fields=["name", "parent", "formula"]):
        new = fix(row.formula)
        if new == row.formula:
            continue
        frappe.db.set_value("Salary Detail", row.name, "formula", new, update_modified=False)
        frappe.get_doc({"doctype": "Comment", "comment_type": "Info", "reference_doctype": "Salary Structure",
                        "reference_name": row.parent,
                        "content": "Patch 0110: rent relief presumed at N500,000 until rent evidence is received."
                        }).insert(ignore_permissions=True)
    frappe.clear_cache()

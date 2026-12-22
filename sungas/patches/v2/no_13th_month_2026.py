"""Patch 0093a: the 13th month is discretionary and is not being paid for 2026. Its formula on every
Salary Structure becomes 0; the previous formula is kept in a comment on the structure so it can be restored
(paste it back on the 13th Month row) in a year it is approved."""
import frappe


def execute():
    for row in frappe.get_all("Salary Detail", filters={"parenttype": "Salary Structure", "salary_component": "13th Month"},
                              fields=["name", "parent", "formula"]):
        if (row.formula or "").strip() == "0":
            continue
        frappe.db.set_value("Salary Detail", row.name, "formula", "0", update_modified=False)
        frappe.get_doc({"doctype": "Comment", "comment_type": "Info", "reference_doctype": "Salary Structure",
                        "reference_name": row.parent,
                        "content": "Patch 0093a: 13th Month switched off (not paid for 2026). Previous formula, "
                                   f"to restore when approved:<br><code>{frappe.utils.escape_html(row.formula or '')}</code>"
                        }).insert(ignore_permissions=True)

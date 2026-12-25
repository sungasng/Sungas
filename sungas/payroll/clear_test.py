"""Patch 0112: System Manager clears a TEST payroll completely so it can be rerun.

Order: bank entries -> other payroll journals (accrual) -> salary slips -> the Payroll Entry itself.
Each submitted document is cancelled first (reversing its ledger postings), then deleted. Runs in the background
and reports to the user when done. Additional Salary, salary assignments and employee data are not touched."""
import frappe
from frappe import _

ROLE = "System Manager"
# A cancelled voucher keeps its (cancelled) ledger rows, which block deletion -- remove them for test vouchers.
LEDGERS = ("GL Entry", "Payment Ledger Entry", "Advance Payment Ledger Entry")


def _journals(payroll_entry):
    parents = set(frappe.get_all("Journal Entry Account", filters={"reference_type": "Payroll Entry",
                                                                    "reference_name": payroll_entry}, pluck="parent"))
    rows = frappe.get_all("Journal Entry", filters={"name": ["in", list(parents) or [""]]},
                          fields=["name", "voucher_type", "docstatus"])
    return sorted(rows, key=lambda r: r.voucher_type != "Bank Entry")


def _remove(doctype, name):
    doc = frappe.get_doc(doctype, name)
    if doc.docstatus == 1:
        doc.flags.ignore_permissions = True
        doc._cancel()  # not cancel(): ERPNext queues a >100-line journal's cancel in the background
    for ledger in LEDGERS:
        if frappe.db.table_exists(ledger):
            frappe.db.delete(ledger, {"voucher_type": doctype, "voucher_no": name})
    frappe.delete_doc(doctype, name, ignore_permissions=True, delete_permanently=True)


@frappe.whitelist(methods=["POST"])
def clear_test_payroll(payroll_entry: str, confirm: str):
    if ROLE not in frappe.get_roles():
        frappe.throw(_("Only a System Manager can clear a test payroll."), frappe.PermissionError)
    if confirm != payroll_entry:
        frappe.throw(_("Type the payroll number exactly to confirm."))
    frappe.get_doc("Payroll Entry", payroll_entry)
    frappe.enqueue(run, queue="long", timeout=3000, payroll_entry=payroll_entry, user=frappe.session.user,
                   job_id=f"clear_test_payroll::{payroll_entry}", deduplicate=True)
    return _("Clearing {0} in the background. You will get a message when it is done.").format(payroll_entry)


def run(payroll_entry, user):
    counts = {"journals": 0, "slips": 0}
    frappe.flags.sungas_payroll_cancel = True
    try:
        for je in _journals(payroll_entry):
            _remove("Journal Entry", je.name)
            counts["journals"] += 1
        for slip in frappe.get_all("Salary Slip", filters={"payroll_entry": payroll_entry}, pluck="name"):
            _remove("Salary Slip", slip)
            counts["slips"] += 1
        if frappe.db.get_value("Payroll Entry", payroll_entry, "docstatus") == 1:
            frappe.db.set_value("Payroll Entry", payroll_entry, "docstatus", 2, update_modified=False)
        frappe.delete_doc("Payroll Entry", payroll_entry, ignore_permissions=True, force=True,
                          delete_permanently=True)
        frappe.db.commit()
        msg = _("{0} cleared: {1} journal entries and {2} salary slips cancelled and deleted.").format(
            payroll_entry, counts["journals"], counts["slips"])
    except Exception:
        frappe.db.rollback()
        frappe.log_error(title=f"Clear test payroll {payroll_entry}")
        msg = _("Clearing {0} stopped and nothing was changed. See Error Log 'Clear test payroll {0}'.").format(
            payroll_entry)
    finally:
        frappe.flags.sungas_payroll_cancel = False
    frappe.publish_realtime("msgprint", msg, user=user)
    return msg

"""Patch 0094: draft salary slips made before approval (0091) must not block the COO's approval.

HRMS refuses to submit a Payroll Entry when slips already exist for the period ("Duplicate Entry"),
because normally slips are only made on submit. Slips that belong to this same Payroll Entry are expected;
slips from any other payroll for the same dates still block, as before."""
import frappe
from frappe import _
from frappe.utils import comma_and, get_link_to_form
from hrms.payroll.doctype.payroll_entry.payroll_entry import PayrollEntry


class PayrollEntryOverride(PayrollEntry):
    def _other_slips(self):
        if not self.employees:
            return []
        return frappe.get_all("Salary Slip", fields=["employee", "name"], filters={
            "employee": ["in", [e.employee for e in self.employees]], "start_date": self.start_date,
            "end_date": self.end_date, "docstatus": ["!=", 2], "payroll_entry": ["!=", self.name]})

    def validate_existing_salary_slips(self):
        other = self._other_slips()
        if other:
            frappe.throw(_("Salary Slip already exists in another payroll for {0} for the given dates").format(
                comma_and([frappe.bold(d.employee) for d in other])) + "<br><br>" + _("Reference: {0}").format(
                comma_and([get_link_to_form("Salary Slip", d.name) for d in other])), title=_("Duplicate Entry"))

    def on_submit(self):
        own = set(frappe.get_all("Salary Slip", filters={"payroll_entry": self.name, "docstatus": ["!=", 2]},
                                 pluck="employee"))
        if own and own >= {e.employee for e in self.employees}:
            self.db_set({"status": "Submitted", "salary_slips_created": 1, "error_message": ""})
            return
        super().on_submit()


HR_ROLES = ("HR Manager", "HR User", "System Manager")
REBUILD_STATES = ("Draft", "Rejected", None, "")


@frappe.whitelist()
def rebuild_slips(payroll_entry: str):
    """Patch 0095: after a fix (salary rule, assignment, attendance), delete this payroll's draft slips and make
    them again in one go. Only HR, only while the payroll is Draft or Rejected."""
    if not set(frappe.get_roles()) & set(HR_ROLES):
        frappe.throw(_("Only HR can rebuild salary slips."), frappe.PermissionError)
    pe = frappe.get_doc("Payroll Entry", payroll_entry)
    if pe.docstatus != 0 or pe.get("workflow_state") not in REBUILD_STATES:
        frappe.throw(_("Slips can only be rebuilt while the payroll is Draft or Rejected (now: {0}).").format(
            pe.get("workflow_state")))
    if frappe.db.exists("Salary Slip", {"payroll_entry": pe.name, "docstatus": 1}):
        frappe.throw(_("Some slips of this payroll are already submitted; they cannot be rebuilt."))
    drafts = frappe.get_all("Salary Slip", filters={"payroll_entry": pe.name, "docstatus": 0}, pluck="name")
    for name in drafts:
        frappe.delete_doc("Salary Slip", name, ignore_permissions=True, delete_permanently=True)
    pe.db_set({"salary_slips_created": 0, "status": "Draft", "error_message": ""})
    pe.add_comment("Info", _("Rebuilt salary slips: {0} draft slips deleted and made again by {1}.").format(
        len(drafts), frappe.session.user))
    frappe.db.commit()
    pe.reload()
    pe.create_salary_slips()
    return len(drafts)

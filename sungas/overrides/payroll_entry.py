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

"""Patch 0109: payroll change controls.

- A salary slip can only be submitted through its approved Payroll Entry (HR could create and submit a one-off slip
  outside the HR > Internal Control > COO chain) and only the COO can cancel a submitted slip (cancel + amend after
  approval would change pay without review). Cancelling the whole Payroll Entry still cancels its slips.
- A Salary Structure Assignment (a pay change) is drafted by HR and submitted by the COO.
- changes_since(): every change to pay, bank details, PIN or TIN since the last payroll, for the review sheet."""
import json

import frappe
from frappe import _
from frappe.utils import add_days, flt, get_datetime, now_datetime

PAY_APPROVER = "COO"
WATCHED = {
    "bank_name": "Bank", "bank_ac_no": "Account number", "iban": "IBAN", "salary_mode": "Salary mode",
    "custom_rsa_pin": "RSA PIN", "custom_pfa": "PFA", "custom_tin": "TIN", "status": "Status",
    "relieving_date": "Relieving date", "date_of_joining": "Date of joining", "branch": "Branch",
    "designation": "Designation", "employee_name": "Name",
}
MASKED = {"bank_ac_no", "iban", "custom_rsa_pin", "custom_tin"}


def _is(role):
    return frappe.session.user == "Administrator" or role in frappe.get_roles()


def slip_before_submit(doc, method=None):
    pe = doc.payroll_entry and frappe.db.get_value("Payroll Entry", doc.payroll_entry, ["docstatus"], as_dict=True)
    if not pe or pe.docstatus != 1:
        frappe.throw(_("A salary slip can only be submitted from its approved Payroll Entry (Submit Salary Slip). "
                       "Add one-off pay or corrections to the next payroll as Additional Salary."),
                     title=_("Not allowed"))
    if not frappe.db.exists("Payroll Employee Detail", {"parent": doc.payroll_entry, "employee": doc.employee}):
        frappe.throw(_("{0} was not on payroll {1} when it was approved.").format(doc.employee, doc.payroll_entry),
                     title=_("Not allowed"))


def slip_before_cancel(doc, method=None):
    if frappe.flags.sungas_payroll_cancel or _is(PAY_APPROVER):
        return
    frappe.throw(_("Only the COO can cancel an approved salary slip. Corrections go into the next payroll as "
                   "Additional Salary."), title=_("Not allowed"))


def ssa_guard(doc, method=None):
    if frappe.flags.in_install or frappe.flags.in_migrate or _is(PAY_APPROVER):
        return
    frappe.throw(_("Pay changes are approved by the COO: save this Salary Structure Assignment as a draft with the "
                   "approval memo attached, and the COO submits it."), title=_("COO approval needed"))


def _mask(field, v):
    v = "" if v is None else str(v)
    return ("****" + v[-4:]) if field in MASKED and len(v) > 4 else v


def changes_since(since, until=None):
    until = until or now_datetime()
    out = []
    for v in frappe.get_all("Version", filters={"ref_doctype": "Employee", "creation": ["between", [since, until]]},
                            fields=["docname", "owner", "creation", "data"], order_by="creation asc",
                            limit_page_length=0):
        try:
            changed = json.loads(v.data or "{}").get("changed") or []
        except ValueError:
            continue
        for field, old, new in changed:
            if field in WATCHED:
                out.append([v.creation, v.docname, WATCHED[field], _mask(field, old), _mask(field, new), v.owner])
    for a in frappe.get_all("Salary Structure Assignment",
                            filters={"docstatus": ["in", [1, 2]], "modified": ["between", [since, until]]},
                            fields=["name", "employee", "base", "from_date", "docstatus", "modified_by", "modified"],
                            limit_page_length=0):
        out.append([a.modified, a.employee, "Pay (salary assignment)",
                    "cancelled" if a.docstatus == 2 else "", f"{flt(a.base):,.2f} from {a.from_date} ({a.name})",
                    a.modified_by])
    names = {e.name: e.employee_name for e in frappe.get_all(
        "Employee", filters={"name": ["in", list({r[1] for r in out}) or [""]]}, fields=["name", "employee_name"])}
    return [[r[0], r[1], names.get(r[1], ""), *r[2:]] for r in sorted(out, key=lambda r: get_datetime(r[0]))]


def last_payroll_cutoff(pe):
    prev = frappe.get_all("Payroll Entry", filters={"docstatus": 1, "end_date": ["<", pe.start_date],
                                                     "company": pe.company},
                          fields=["modified"], order_by="end_date desc", limit=1)
    return prev[0].modified if prev else add_days(pe.start_date, -31)

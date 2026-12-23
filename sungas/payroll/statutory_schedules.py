"""Patch 0107: PAYE schedule per state tax office and pension schedule per PFA, for Finance after COO approval.

Totals tie to the posted payroll journal: PAYE per state = 6212 credit for that Tax State; pension = 6211 credit
(Pension Employee on the slip + Pension Employer worked out with the slip's own formula).
Staff missing a TIN / RSA PIN / PFA are listed on a "Missing details" sheet, never silently dropped.
The pension layout is the standard PenCom schedule until each PFA's own template is received.
"""
from __future__ import annotations

import io

import frappe
from frappe import _
from frappe.utils import flt, getdate
from openpyxl import Workbook
from openpyxl.styles import Font

from sungas.payroll.bank_upload import BANK_UPLOAD_ROLES
from sungas.payroll.posting import employer_costs, rollup_states

PAYE = "PAYE"
PENSION_EMPLOYEE = "Pension Employee"
PENSION_EMPLOYER = "Pension Employer"
UNASSIGNED_PFA = "No PFA on record"


def _guard(payroll_entry):
    if not set(frappe.get_roles()) & set(BANK_UPLOAD_ROLES):
        frappe.throw(_("Only Finance (Head of Finance / Accounts Manager) can download statutory schedules."),
                     frappe.PermissionError)
    pe = frappe.get_doc("Payroll Entry", payroll_entry)
    if pe.docstatus != 1:
        frappe.throw(_("Payroll {0} is not approved yet.").format(payroll_entry))
    return pe


def _slips(pe):
    names = frappe.get_all("Salary Slip", filters={"payroll_entry": pe.name, "docstatus": 1}, pluck="name",
                           order_by="employee_name asc")
    if not names:
        frappe.throw(_("Payroll {0} has no submitted salary slips: click Submit Salary Slip first.").format(pe.name))
    return [frappe.get_doc("Salary Slip", n) for n in names]


def _employees(slips):
    return {e.name: e for e in frappe.get_all(
        "Employee", filters={"name": ["in", [s.employee for s in slips]]},
        fields=["name", "employee_name", "first_name", "middle_name", "last_name", "state_of_residence",
                "custom_tin", "custom_rsa_pin", "custom_pfa", "custom_pension_exempt_reason"],
        limit_page_length=0)}


def _amount(rows, component):
    return flt(sum(flt(r.amount) for r in rows if r.salary_component == component), 2)


def paye_rows(slips, emps, minimum):
    states = rollup_states({s.employee: emps[s.employee].state_of_residence for s in slips}, minimum)
    rows = []
    for s in slips:
        tax = _amount(s.deductions, PAYE)
        if tax <= 0:
            continue
        e = emps[s.employee]
        rows.append({"state": states[s.employee], "employee": s.employee, "name": s.employee_name,
                     "tin": e.custom_tin or "", "gross": flt(s.gross_pay, 2), "paye": tax})
    return rows


def pension_rows(slips, emps, employer_of):
    rows = []
    for s in slips:
        ee = _amount(s.deductions, PENSION_EMPLOYEE)
        er = flt(employer_of(s), 2)
        if ee <= 0 and er <= 0:
            continue
        e = emps[s.employee]
        rows.append({"pfa": (e.custom_pfa or "").strip() or UNASSIGNED_PFA, "employee": s.employee,
                     "name": s.employee_name, "surname": e.last_name or "", "first": e.first_name or "",
                     "middle": e.middle_name or "", "pin": e.custom_rsa_pin or "", "employee_amt": ee,
                     "employer_amt": er, "total": flt(ee + er, 2)})
    return rows


def _sheet(wb, title, header, body, total_cols):
    ws = wb.create_sheet(title[:31])
    ws.append(header)
    for c in ws[1]:
        c.font = Font(bold=True)
    for r in body:
        ws.append(r)
    ws.append(["TOTAL"] + [""] * (len(header) - 1))
    last = ws.max_row
    for col in total_cols:
        ws.cell(last, col, flt(sum(flt(r[col - 1]) for r in body), 2)).font = Font(bold=True)
    for i in range(1, len(header) + 1):
        ws.column_dimensions[ws.cell(1, i).column_letter].width = 22
    return ws


def _missing(wb, rows, key, label):
    gaps = [r for r in rows if not r[key]]
    if gaps:
        _sheet(wb, "Missing details", ["Employee", "Name", "Missing"],
               [[r["employee"], r["name"], label] for r in gaps], [])
    return len(gaps)


def _save(pe, name, wb):
    buf = io.BytesIO(); wb.save(buf)
    f = frappe.get_doc({"doctype": "File", "file_name": name, "content": buf.getvalue(), "is_private": 1,
                        "attached_to_doctype": "Payroll Entry", "attached_to_name": pe.name})
    f.flags.ignore_permissions = True
    f.save()
    return f.file_url


def _period(pe):
    return getdate(pe.end_date).strftime("%b %Y").upper()


@frappe.whitelist()
def generate_paye_schedule(payroll_entry: str) -> dict:
    pe = _guard(payroll_entry)
    slips = _slips(pe)
    emps = _employees(slips)
    minimum = frappe.db.get_single_value("Sungas Settings", "payroll_dimension_min_staff") or 5
    rows = paye_rows(slips, emps, minimum)
    wb = Workbook(); wb.remove(wb.active)
    by_state = {}
    for r in rows:
        by_state.setdefault(r["state"], []).append(r)
    summary = []
    for st in sorted(by_state):
        body = [[i, r["tin"], r["employee"], r["name"], r["gross"], r["paye"]] for i, r in enumerate(by_state[st], 1)]
        _sheet(wb, st, ["S/N", "TIN", "Staff ID", "Name", f"Gross pay {_period(pe)}", "PAYE deducted"], body, [5, 6])
        summary.append([st, len(body), flt(sum(r["paye"] for r in by_state[st]), 2)])
    _sheet(wb, "Summary", ["Tax State", "Staff", "PAYE (ties to 6212)"], summary, [2, 3])
    wb.move_sheet("Summary", offset=-(len(wb.sheetnames) - 1))
    missing = _missing(wb, rows, "tin", "TIN")
    url = _save(pe, f"PAYE_Schedule_{pe.name}.xlsx", wb)
    return {"file_url": url, "row_count": len(rows), "total": flt(sum(r["paye"] for r in rows), 2), "missing": missing}


@frappe.whitelist()
def generate_pension_schedule(payroll_entry: str) -> dict:
    pe = _guard(payroll_entry)
    slips = _slips(pe)
    emps = _employees(slips)
    structures = {}

    def employer_of(s):
        st = structures.setdefault(s.salary_structure, frappe.get_cached_doc("Salary Structure", s.salary_structure))
        return employer_costs(s, st).get(PENSION_EMPLOYER, 0)

    rows = pension_rows(slips, emps, employer_of)
    wb = Workbook(); wb.remove(wb.active)
    by_pfa = {}
    for r in rows:
        by_pfa.setdefault(r["pfa"], []).append(r)
    summary = []
    for pfa in sorted(by_pfa):
        body = [[i, r["pin"], r["surname"], r["first"], r["middle"], r["employee"], r["employee_amt"],
                 r["employer_amt"], r["total"]] for i, r in enumerate(by_pfa[pfa], 1)]
        _sheet(wb, pfa, ["S/N", "RSA PIN", "Surname", "First name", "Other names", "Staff ID",
                         "Employee contribution", "Employer contribution", "Total"], body, [7, 8, 9])
        summary.append([pfa, len(body), flt(sum(r["total"] for r in by_pfa[pfa]), 2)])
    _sheet(wb, "Summary", ["PFA", "Staff", "Total pension (ties to 6211)"], summary, [2, 3])
    wb.move_sheet("Summary", offset=-(len(wb.sheetnames) - 1))
    missing = _missing(wb, rows, "pin", "RSA PIN")
    url = _save(pe, f"Pension_Schedule_{pe.name}.xlsx", wb)
    return {"file_url": url, "row_count": len(rows), "total": flt(sum(r["total"] for r in rows), 2),
            "missing": missing, "no_pfa": len(by_pfa.get(UNASSIGNED_PFA, []))}

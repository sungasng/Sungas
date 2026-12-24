"""Patch 0092: payroll review sheet -- one spreadsheet row per salary slip for Internal Control / COO review.

Sheet "Slips": staff details, days, every earning and deduction as its own column, gross, deductions, net,
last month's net, the change and flags (joiner, leaver, pro-rated, pay change > 10%, no bank account).
Sheet "Summary": totals by branch and department, and the payroll totals.
"""
from __future__ import annotations

import io

import frappe
from frappe import _
from frappe.utils import flt, getdate
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill
from openpyxl.utils import get_column_letter

REVIEW_ROLES = ("Internal Control", "COO", "HR Manager", "HR User", "LPG Head of Finance",
                "Accounts Manager", "System Manager")
CHANGE_FLAG = 0.10
HEAD = PatternFill("solid", fgColor="1F3A5F")
FLAG = PatternFill("solid", fgColor="FDEBD0")


def _rows(pe):
    slips = frappe.get_all("Salary Slip", filters={"payroll_entry": pe.name, "docstatus": ["!=", 2]},
                           fields=["name", "employee", "employee_name", "payment_days", "total_working_days",
                                   "gross_pay", "total_deduction", "net_pay", "bank_account_no", "docstatus"],
                           order_by="employee_name asc", limit_page_length=0)
    if not slips:
        frappe.throw(_("Payroll {0} has no salary slips yet: click Create Salary Slips first.").format(pe.name))
    names = [s.name for s in slips]
    details = frappe.get_all("Salary Detail", filters={"parent": ["in", names], "parenttype": "Salary Slip"},
                             fields=["parent", "parentfield", "salary_component", "amount"], limit_page_length=0)
    emps = {e.name: e for e in frappe.get_all(
        "Employee", filters={"name": ["in", [s.employee for s in slips]]},
        fields=["name", "branch", "department", "designation", "date_of_joining", "relieving_date"],
        limit_page_length=0)}
    prev = {}
    for p in frappe.get_all("Salary Slip", filters={"employee": ["in", list(emps)], "docstatus": 1,
                                                    "end_date": ["<", pe.start_date]},
                            fields=["employee", "net_pay", "end_date"], order_by="end_date desc", limit_page_length=0):
        prev.setdefault(p.employee, p.net_pay)
    earn, ded, amounts = [], [], {}
    for d in details:
        bucket = earn if d.parentfield == "earnings" else ded
        if d.salary_component not in bucket:
            bucket.append(d.salary_component)
        key = (d.parent, d.parentfield, d.salary_component)
        amounts[key] = amounts.get(key, 0) + flt(d.amount)
    start, end = getdate(pe.start_date), getdate(pe.end_date)
    out = []
    for s in slips:
        e = emps.get(s.employee) or frappe._dict()
        last = prev.get(s.employee)
        change = flt(s.net_pay) - flt(last) if last is not None else None
        flags = []
        if e.date_of_joining and start <= getdate(e.date_of_joining) <= end:
            flags.append("Joiner")
        if e.relieving_date and getdate(e.relieving_date) <= end:
            flags.append("Leaver")
        if flt(s.payment_days) < flt(s.total_working_days):
            flags.append("Pro-rated")
        if last and abs(change) > CHANGE_FLAG * flt(last):
            flags.append(f"Pay change {change / flt(last):+.0%}")
        if last is None:
            flags.append("No previous slip")
        if not s.bank_account_no:
            flags.append("No bank account")
        out.append({"slip": s, "emp": e, "last": last, "change": change, "flags": flags,
                    "earn": [amounts.get((s.name, "earnings", c), 0) for c in earn],
                    "ded": [amounts.get((s.name, "deductions", c), 0) for c in ded]})
    return out, earn, ded


def _header(ws, cols):
    ws.append(cols)
    for c in ws[1]:
        c.font, c.fill = Font(bold=True, color="FFFFFF"), HEAD
    ws.freeze_panes = "C2"


def _build(pe) -> bytes:
    rows, earn, ded = _rows(pe)
    wb = Workbook()
    ws = wb.active
    ws.title = "Slips"
    fixed = ["Employee", "Name", "Branch", "Department", "Designation", "Joined", "Relieving date",
             "Working days", "Payment days"]
    tail = ["Gross pay"] + ded + ["Total deductions", "Net pay", "Last month net", "Change", "Change %",
                                  "Flags", "Slip", "Slip status"]
    _header(ws, fixed + earn + tail)
    money_from = len(fixed) + 1
    for r in rows:
        s, e = r["slip"], r["emp"]
        ws.append([s.employee, s.employee_name, e.branch, e.department, e.designation, e.date_of_joining,
                   e.relieving_date, s.total_working_days, s.payment_days, *r["earn"], s.gross_pay, *r["ded"],
                   s.total_deduction, s.net_pay, r["last"], r["change"],
                   (r["change"] / flt(r["last"])) if r["last"] else None, ", ".join(r["flags"]), s.name,
                   "Draft" if s.docstatus == 0 else "Submitted"])
        if r["flags"]:
            ws.cell(ws.max_row, len(fixed + earn + tail) - 2).fill = FLAG
    last_money = len(fixed + earn + tail) - 4
    for row in ws.iter_rows(min_row=2, min_col=money_from, max_col=last_money):
        for c in row:
            c.number_format = "#,##0.00"
    for row in ws.iter_rows(min_row=2, min_col=last_money + 1, max_col=last_money + 1):
        row[0].number_format = "0.0%"
    n = ws.max_row
    ws.append(["TOTAL"] + [""] * (len(fixed) - 1) + [
        f"=SUBTOTAL(9,{get_column_letter(i)}2:{get_column_letter(i)}{n})" for i in range(money_from, last_money + 1)])
    for c in ws[ws.max_row]:
        c.font = Font(bold=True)
        c.number_format = "#,##0.00"
    ws.auto_filter.ref = f"A1:{get_column_letter(ws.max_column)}{n}"
    for i, w in enumerate([14, 30, 16, 22, 22, 12, 12, 9, 9], 1):
        ws.column_dimensions[get_column_letter(i)].width = w
    for i in range(money_from, ws.max_column + 1):
        ws.column_dimensions[get_column_letter(i)].width = 15
    ws.column_dimensions[get_column_letter(last_money + 2)].width = 40

    sm = wb.create_sheet("Summary")
    sm.append([f"Payroll {pe.name}: {pe.start_date} to {pe.end_date}"])
    sm["A1"].font = Font(bold=True, size=13)
    tot = lambda k: sum(flt(r["slip"][k]) for r in rows)
    for label, v in [("Staff paid", len(rows)), ("Gross pay", tot("gross_pay")),
                     ("Total deductions", tot("total_deduction")), ("Net pay", tot("net_pay")),
                     ("Staff with flags", sum(1 for r in rows if r["flags"]))]:
        sm.append([label, v])
    for comp_list, key, title in ((earn, "earn", "Earnings"), (ded, "ded", "Deductions")):
        sm.append([]); sm.append([title, "Total"]); sm.cell(sm.max_row, 1).font = Font(bold=True)
        for i, c in enumerate(comp_list):
            sm.append([c, sum(r[key][i] for r in rows)])
    for field, title in (("branch", "By branch"), ("department", "By department")):
        sm.append([]); sm.append([title, "Staff", "Gross", "Net"]); sm.cell(sm.max_row, 1).font = Font(bold=True)
        groups = {}
        for r in rows:
            g = groups.setdefault(r["emp"].get(field) or "(none)", [0, 0, 0])
            g[0] += 1; g[1] += flt(r["slip"].gross_pay); g[2] += flt(r["slip"].net_pay)
        for k in sorted(groups):
            sm.append([k, *groups[k]])
    for row in sm.iter_rows(min_row=2, min_col=2, max_col=4):
        for c in row:
            if isinstance(c.value, float):
                c.number_format = "#,##0.00"
    sm.column_dimensions["A"].width = 34
    for col in "BCD":
        sm.column_dimensions[col].width = 18
    from sungas.payroll.controls import changes_since, last_payroll_cutoff
    ch = wb.create_sheet("Changes")
    since = last_payroll_cutoff(pe)
    ch.append([f"Changes to pay, bank details, PIN/TIN and status since {since} -- Internal Control signs off"])
    ch["A1"].font = Font(bold=True)
    _header_row = ["When", "Employee", "Name", "What changed", "Before", "After", "Changed by"]
    ch.append(_header_row)
    for c in ch[2]:
        c.font = Font(bold=True)
    for r in changes_since(since):
        ch.append(r)
    for col, w in zip("ABCDEFG", [20, 14, 30, 24, 26, 34, 30]):
        ch.column_dimensions[col].width = w
    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()


@frappe.whitelist()
def generate(payroll_entry: str) -> dict:
    if not set(frappe.get_roles()) & set(REVIEW_ROLES):
        frappe.throw(_("Only HR, Internal Control, the COO and Finance can download the payroll review sheet."),
                     frappe.PermissionError)
    pe = frappe.get_doc("Payroll Entry", payroll_entry)
    name = f"Payroll_Review_{pe.name}.xlsx"
    f = frappe.get_doc({"doctype": "File", "file_name": name, "content": _build(pe), "is_private": 1,
                        "attached_to_doctype": "Payroll Entry", "attached_to_name": pe.name})
    f.flags.ignore_permissions = True
    f.save()
    return {"file_url": f.file_url, "file_name": name}

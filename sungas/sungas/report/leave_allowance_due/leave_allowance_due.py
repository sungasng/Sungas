"""Patch 0095: who has a Leave Allowance due in a month, and how much (staff handbook rules, as 0093b / 0093c)."""
import frappe
from frappe import _
from frappe.utils import add_months, flt, get_first_day, get_last_day, getdate, today

SENIOR = ("G1", "G2", "G3")
MINIMUM = 27000
BASIC_SHARE = 0.40  # Basic Pay = 40% of monthly pay (Sungas Standard)


def due(month_start):
    start, end = getdate(get_first_day(month_start)), getdate(get_last_day(month_start))
    rows = []
    for e in frappe.get_all("Employee", filters={"status": "Active", "grade_level": ["is", "set"]},
                            fields=["name", "employee_name", "grade_level", "branch", "department", "date_of_joining"],
                            limit_page_length=0):
        j = getdate(e.date_of_joining) if e.date_of_joining else None
        if not j or j.month != start.month or start.year - j.year < 1:
            continue
        base = frappe.db.get_value("Salary Structure Assignment",
                                   {"employee": e.name, "docstatus": 1, "from_date": ["<=", end]}, "base",
                                   order_by="from_date desc")
        if base is None:
            continue
        basic = flt(base) * BASIC_SHARE
        amount = 0.10 * basic * 12
        if e.grade_level in SENIOR and amount < MINIMUM:
            amount = MINIMUM
        rows.append({**e, "years": start.year - j.year, "anniversary": j.replace(year=start.year) if not (j.month == 2 and j.day == 29) else end,
                     "base": basic, "amount": amount, "staff": "Senior" if e.grade_level in SENIOR else "Junior"})
    return sorted(rows, key=lambda r: (r["anniversary"], r["employee_name"]))


def execute(filters=None):
    month = (filters or {}).get("month") or add_months(today(), 1)
    cols = [
        {"label": _("Employee"), "fieldname": "name", "fieldtype": "Link", "options": "Employee", "width": 130},
        {"label": _("Name"), "fieldname": "employee_name", "width": 200},
        {"label": _("Grade"), "fieldname": "grade_level", "width": 70},
        {"label": _("Staff"), "fieldname": "staff", "width": 80},
        {"label": _("Branch"), "fieldname": "branch", "fieldtype": "Link", "options": "Branch", "width": 130},
        {"label": _("Joined"), "fieldname": "date_of_joining", "fieldtype": "Date", "width": 100},
        {"label": _("Anniversary"), "fieldname": "anniversary", "fieldtype": "Date", "width": 100},
        {"label": _("Years"), "fieldname": "years", "fieldtype": "Int", "width": 60},
        {"label": _("Monthly basic"), "fieldname": "base", "fieldtype": "Currency", "width": 120},
        {"label": _("Leave Allowance"), "fieldname": "amount", "fieldtype": "Currency", "width": 130},
    ]
    data = due(month)
    total = sum(r["amount"] for r in data)
    msg = _("{0} staff, total {1}, due in {2}").format(len(data), frappe.format_value(total, "Currency"),
                                                         getdate(month).strftime("%B %Y"))
    return cols, data, msg


def notify_hr():
    """Monthly on the 20th: next month's list to HR (bell + email)."""
    from sungas.lpg_fill import role_users
    from sungas.utils import bell
    month = add_months(today(), 1)
    rows = due(month)
    users = role_users(("HR Manager",))
    if not users:
        return
    label = getdate(month).strftime("%B %Y")
    total = sum(r["amount"] for r in rows)
    subject = f"Leave Allowance due in {label}: {len(rows)} staff, ₦{total:,.0f}"
    body = "".join(f"<tr><td>{r['employee_name']}</td><td>{r['grade_level']}</td><td>{r['anniversary']}</td>"
                   f"<td style='text-align:right'>₦{r['amount']:,.0f}</td></tr>" for r in rows)
    html = (f"<p>{subject}. Check the dates of joining and grades before payroll.</p>"
            f"<table border='1' cellpadding='4'><tr><th>Name</th><th>Grade</th><th>Anniversary</th><th>Amount</th></tr>"
            f"{body}</table><p>Report: Leave Allowance Due.</p>") if rows else f"<p>{subject}.</p>"
    bell.ring(users, subject, html, "Report", "Leave Allowance Due")
    frappe.sendmail(recipients=users, subject=f"[SCL] {subject}", message=html, now=False)

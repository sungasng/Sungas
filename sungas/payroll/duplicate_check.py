"""Patch 0080: warn Finance before a payroll run when staff records share a mobile, NIN, BVN or bank account."""
import hashlib
import re
from collections import defaultdict

import frappe
from frappe.utils import escape_html

KEYS = {"cell_number": ("Mobile", 10), "custom_nin": ("NIN", 11), "custom_bvn": ("BVN", 11),
        "bank_ac_no": ("Bank account", 10)}
FINANCE_ROLES = ("LPG Head of Finance", "Accounts Manager")
TAG = "[sungas-dup-check:"


def _norm(value, n):
    d = re.sub(r"\D", "", value or "")
    return d[-n:] if len(d) >= 6 else ""


def find_duplicates(employees) -> list:
    """Groups of non-Left staff sharing a value, where at least one is in this payroll. Values masked."""
    in_run = set(employees or [])
    if not in_run:
        return []
    rows = frappe.get_all("Employee", filters={"status": ("!=", "Left")},
                          fields=["name", "employee_name", "branch"] + list(KEYS))
    out = []
    for field, (label, n) in KEYS.items():
        groups = defaultdict(list)
        for r in rows:
            key = _norm(r.get(field), n)
            if key:
                groups[key].append(r)
        for key, g in sorted(groups.items()):
            if len(g) > 1 and any(r.name in in_run for r in g):
                out.append({"field": label, "value": "\u2022\u2022\u2022\u2022" + key[-4:],
                            "employees": [{"name": r.name, "employee_name": r.employee_name, "branch": r.branch,
                                           "in_run": r.name in in_run} for r in sorted(g, key=lambda x: x.name)]})
    return out


def _employees(doc):
    return [r.employee for r in (doc.get("employees") or []) if r.employee]


def _html(dups) -> str:
    rows = "".join(
        f"<tr><td>{d['field']}</td><td>{d['value']}</td><td>"
        + "<br>".join(f"{escape_html(e['name'])} {escape_html(e['employee_name'] or '')} ({escape_html(e['branch'] or '-')})"
                      + ("" if e["in_run"] else " <i>(not in this run)</i>") for e in d["employees"])
        + "</td></tr>" for d in dups)
    return ("<p>These staff records share details. One person may be paid twice. Check them before this payroll "
            "is approved (merge the duplicate in HR or remove it from the run).</p>"
            "<table class='table table-bordered'><tr><th>Shared</th><th>Ends with</th><th>Staff records</th></tr>"
            f"{rows}</table>")


def _signature(dups) -> str:
    raw = "|".join(f"{d['field']}:{','.join(e['name'] for e in d['employees'])}" for d in dups)
    return hashlib.sha1(raw.encode()).hexdigest()[:12]


def _finance_users() -> list:
    return sorted(set(frappe.get_all("Has Role", filters={"role": ("in", FINANCE_ROLES), "parenttype": "User"},
                                     pluck="parent")))


@frappe.whitelist()
def check(payroll_entry: str) -> list:
    doc = frappe.get_doc("Payroll Entry", payroll_entry)
    doc.check_permission("read")
    return find_duplicates(_employees(doc))


def warn(doc, method=None):
    """on_update / before_submit: show the warning; tell Finance once per set of findings (comment + bell/e-mail)."""
    dups = find_duplicates(_employees(doc))
    if not dups:
        return
    frappe.msgprint(_html(dups), title=f"{len(dups)} possible duplicate staff in this payroll", indicator="orange")
    sig = _signature(dups)
    if frappe.db.exists("Comment", {"reference_doctype": "Payroll Entry", "reference_name": doc.name,
                                    "content": ("like", f"%{TAG}{sig}]%")}):
        return
    doc.add_comment("Comment", _html(dups) + f"<span style='display:none'>{TAG}{sig}]</span>")
    from sungas.utils import bell

    bell.approval(_finance_users(), f"Check {len(dups)} possible duplicate staff before payroll {doc.name}",
                  _html(dups), "Payroll Entry", doc.name, state="Duplicate staff check")

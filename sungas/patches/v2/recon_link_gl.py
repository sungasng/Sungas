"""Patch 0085b: link each Collection Account to its ERPNext bank ledger, whose name carries the account number in
brackets ('1402 - GT Bank - Current Acc (0001830144) - SCL') or its last four digits ('1422 - GT Bank - SCL/IKEJA....9287
- SCL'). A last-four match is used only when exactly one account ends with those digits. R4 (cash) needs the link."""
import re

import frappe


def execute():
    full, last4 = {}, {}
    for a in frappe.get_all("Account", filters={"account_type": "Bank", "is_group": 0}, pluck="name"):
        for n in re.findall(r"\((\d{10})\)", a):
            full.setdefault(n, a)
        for n in re.findall(r"\.{2,}(\d{4})\b", a):
            last4.setdefault(n, []).append(a)
    accts = frappe.get_all("Sungas Collection Account", filters={"gl_account": ["is", "not set"]}, pluck="name")
    for c in accts:
        gl = full.get(c)
        if not gl:
            same = [x for x in accts if x[-4:] == c[-4:]]
            hits = last4.get(c[-4:], [])
            gl = hits[0] if len(hits) == 1 and len(same) == 1 else None
        if gl:
            frappe.db.set_value("Sungas Collection Account", c, "gl_account", gl)

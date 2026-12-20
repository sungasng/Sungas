"""Patch 0083 -- R1: ERPNext card payments per till and day against the provider's terminal report (tolerance ₦0)."""
import re
from collections import defaultdict

import frappe
from frappe import _
from frappe.utils import flt

CARD = re.compile(r"card|pos|terminal", re.I)


def card_modes():
    linked = set(frappe.get_all("Sungas Payment Provider", filters={"mode_of_payment": ["is", "set"]}, pluck="mode_of_payment"))
    return linked or {m.name for m in frappe.get_all("Mode of Payment", fields=["name", "type"])
                      if m.type != "Cash" and CARD.search(m.name)}


def build(f):
    chans = frappe.get_all("Sungas Payment Channel", filters={"channel_type": "POS terminal", "terminal_id": ["is", "set"]},
                           fields=["terminal_id", "plant", "pos_profile", "status"])
    by_tid = {c.terminal_id: c for c in chans}
    till_tids = defaultdict(list)
    for c in chans:
        if c.pos_profile:
            till_tids[c.pos_profile].append(c.terminal_id)
    prov = defaultdict(float)
    for r in frappe.db.sql("""select txn_date, terminal_id, sum(amount) amt from `tabSungas Provider Transaction`
            where method='Card' and coalesce(status,'success') in ('success','successful','approved')
            and txn_date between %s and %s group by txn_date, terminal_id""", (f["from_date"], f["to_date"]), as_dict=True):
        prov[(str(r.txn_date), r.terminal_id)] += flt(r.amt)
    modes = card_modes()
    erp = defaultdict(float)
    if modes:
        for r in frappe.db.sql("""select pi.posting_date d, pi.pos_profile till, sum(p.amount) amt
                from `tabPOS Invoice` pi join `tabSales Invoice Payment` p on p.parent = pi.name and p.parenttype = 'POS Invoice'
                where pi.docstatus = 1 and pi.posting_date between %s and %s and p.mode_of_payment in %s
                group by pi.posting_date, pi.pos_profile""", (f["from_date"], f["to_date"], tuple(modes)), as_dict=True):
            erp[(str(r.d), r.till)] += flt(r.amt)
    rows, used = [], set()
    tills = {t for _, t in erp} | set(till_tids)
    days = sorted({d for d, _ in erp} | {d for d, _ in prov})
    for d in days:
        for till in sorted(t for t in tills if t):
            tids = till_tids.get(till, [])
            p = sum(prov.get((d, t), 0) for t in tids)
            used |= {(d, t) for t in tids}
            e = erp.get((d, till), 0)
            if not e and not p:
                continue
            plant = frappe.get_cached_value("POS Profile", till, "warehouse")
            status = ("No terminal linked to this till" if not tids else "Matched" if round(e - p, 2) == 0
                      else "Difference")
            rows.append({"date": d, "plant": plant, "till": till, "terminals": ", ".join(tids), "erp_card": e,
                         "provider": p, "difference": e - p, "status": status})
    for (d, t), p in prov.items():
        if (d, t) in used:
            continue
        c = by_tid.get(t)
        rows.append({"date": d, "plant": c.plant if c else None, "till": None, "terminals": t, "erp_card": 0,
                     "provider": p, "difference": -p,
                     "status": "No till linked to this terminal" if c else "Terminal not in the register"})
    if f.get("plant"):
        rows = [r for r in rows if r["plant"] == f["plant"]]
    if f.get("only_differences"):
        rows = [r for r in rows if r["status"] != "Matched"]
    return sorted(rows, key=lambda r: (r["date"], r["plant"] or "", r["till"] or ""))


def execute(filters=None):
    f = filters or {}
    cols = [
        {"fieldname": "date", "label": _("Date"), "fieldtype": "Date", "width": 100},
        {"fieldname": "plant", "label": _("Plant"), "fieldtype": "Link", "options": "Warehouse", "width": 150},
        {"fieldname": "till", "label": _("Till"), "fieldtype": "Link", "options": "POS Profile", "width": 150},
        {"fieldname": "terminals", "label": _("Terminal(s)"), "fieldtype": "Data", "width": 150},
        {"fieldname": "erp_card", "label": _("ERPNext card sales"), "fieldtype": "Currency", "width": 140},
        {"fieldname": "provider", "label": _("Provider report"), "fieldtype": "Currency", "width": 140},
        {"fieldname": "difference", "label": _("Difference"), "fieldtype": "Currency", "width": 120},
        {"fieldname": "status", "label": _("Status"), "fieldtype": "Data", "width": 220},
    ]
    return cols, build(f)

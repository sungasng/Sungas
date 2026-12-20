"""Patch 0084 -- every terminal, virtual account and merchant / payout code seen on statements or provider reports
that is not in the Payment Channel register."""
import frappe
from frappe import _

SOURCES = (("Sungas Bank Event", "terminal_id", "Terminal"), ("Sungas Bank Event", "virtual_account", "Virtual account"),
           ("Sungas Bank Event", "merchant_id", "Merchant ID"), ("Sungas Provider Transaction", "terminal_id", "Terminal"),
           ("Sungas Provider Transaction", "virtual_account", "Virtual account"))


def build():
    known = set()
    for c in frappe.get_all("Sungas Payment Channel", fields=["terminal_id", "virtual_account"]):
        known |= {c.terminal_id, c.virtual_account}
    out = {}
    for dt, field, kind in SOURCES:
        acct = "collection_account" if dt == "Sungas Bank Event" else "provider"
        date = "posting_date" if dt == "Sungas Bank Event" else "txn_date"
        for r in frappe.db.sql(f"""select `{field}` code, count(*) n, sum(amount) amt, min(`{date}`) first, max(`{date}`) last,
                group_concat(distinct `{acct}`) src from `tab{dt}` where ifnull(`{field}`, '') != '' group by `{field}`""",
                               as_dict=True):
            if r.code in known:
                continue
            k = (r.code, kind)
            x = out.setdefault(k, {"code": r.code, "kind": kind, "lines": 0, "amount": 0, "first_seen": r.first,
                                   "last_seen": r.last, "seen_in": set()})
            x["lines"] += r.n
            x["amount"] += r.amt or 0
            x["first_seen"], x["last_seen"] = min(x["first_seen"], r.first), max(x["last_seen"], r.last)
            x["seen_in"] |= set((r.src or "").split(","))
    rows = []
    for x in out.values():
        x["seen_in"] = ", ".join(sorted(s for s in x["seen_in"] if s))
        x["action"] = ("Tell Treasury which provider this merchant number is" if x["kind"] == "Merchant ID"
                       else "Tick the row, then Add to register with its plant")
        rows.append(x)
    return sorted(rows, key=lambda r: -r["amount"])


def execute(filters=None):
    cols = [
        {"fieldname": "code", "label": _("Code"), "fieldtype": "Data", "width": 150},
        {"fieldname": "kind", "label": _("Kind"), "fieldtype": "Data", "width": 120},
        {"fieldname": "lines", "label": _("Lines"), "fieldtype": "Int", "width": 70},
        {"fieldname": "amount", "label": _("Amount"), "fieldtype": "Currency", "width": 140},
        {"fieldname": "first_seen", "label": _("First seen"), "fieldtype": "Date", "width": 100},
        {"fieldname": "last_seen", "label": _("Last seen"), "fieldtype": "Date", "width": 100},
        {"fieldname": "seen_in", "label": _("Seen in"), "fieldtype": "Data", "width": 180},
        {"fieldname": "action", "label": _("What to do"), "fieldtype": "Data", "width": 300},
    ]
    return cols, build()

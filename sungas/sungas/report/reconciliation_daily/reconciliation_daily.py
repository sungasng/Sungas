"""Patch 0085 -- reconciliation dashboard: open cases per plant (by match, overdue, oldest), unmatched credits,
statements and reports not imported up to the last working day."""
import frappe
from frappe import _

from sungas.recon_pack import daily_rows, freshness


def execute(filters=None):
    f = filters or {}
    rows = daily_rows(f.get("date"))
    from sungas.overrides.case_scope import _plants, _recon_scoped

    user = frappe.session.user
    if _recon_scoped(user):  # 0087: a Plant Manager sees only her own plants
        mine = set(_plants(user))
        rows = [r for r in rows if r["plant"] in mine]
    cols = [
        {"fieldname": "plant", "label": _("Plant"), "fieldtype": "Data", "width": 160},
        {"fieldname": "day_closed", "label": _("Day closed by PM"), "fieldtype": "Data", "width": 110},
        {"fieldname": "open", "label": _("Open cases"), "fieldtype": "Int", "width": 95},
        {"fieldname": "overdue", "label": _("Overdue"), "fieldtype": "Int", "width": 80},
        {"fieldname": "awaiting", "label": _("Awaiting approval"), "fieldtype": "Int", "width": 120},
        {"fieldname": "oldest", "label": _("Oldest (days)"), "fieldtype": "Int", "width": 100},
        {"fieldname": "r1", "label": _("Card sales"), "fieldtype": "Int", "width": 75},
        {"fieldname": "r2", "label": _("Card payout"), "fieldtype": "Int", "width": 80},
        {"fieldname": "r3", "label": _("Transfers"), "fieldtype": "Int", "width": 85},
        {"fieldname": "r4", "label": _("Cash deposits"), "fieldtype": "Int", "width": 75},
        {"fieldname": "own", "label": _("Own accounts"), "fieldtype": "Int", "width": 110},
        {"fieldname": "open_amount", "label": _("Open differences"), "fieldtype": "Currency", "width": 140},
        {"fieldname": "unmatched_lines", "label": _("Unmatched credits"), "fieldtype": "Int", "width": 120},
        {"fieldname": "unmatched", "label": _("Unmatched amount"), "fieldtype": "Currency", "width": 140},
    ]
    late = freshness()
    msg = ("<b>" + _("Not imported up to the last working day:") + "</b> " +
           "; ".join(f"{x['what']} (latest {x['last']})" for x in late)) if late else _("All statements and reports are up to date.")
    top = [r for r in rows if r["open"]][:12]
    chart = {"data": {"labels": [r["plant"].replace(" - SCL", "") for r in top],
                      "datasets": [{"name": _("Open"), "values": [r["open"] for r in top]},
                                   {"name": _("Overdue"), "values": [r["overdue"] for r in top]}]},
             "type": "bar"} if top else None
    return cols, rows, msg, chart

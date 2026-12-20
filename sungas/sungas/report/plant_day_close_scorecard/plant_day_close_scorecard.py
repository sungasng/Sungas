"""Patch 0087a -- each Plant Manager's on-time day-close rate for the month (Finance page)."""
from frappe import _

from sungas.recon_close import ON_TIME_BY_HOUR, scorecard


def execute(filters=None):
    f = filters or {}
    rows = scorecard(f.get("month"))
    for r in rows:
        r["avg_close"] = (f"{int(r['avg_hours']):02d}:{int(round((r['avg_hours'] % 1) * 60)) % 60:02d} next day"
                          if r["avg_hours"] is not None and r["avg_hours"] < 24 else
                          (f"{r['avg_hours']:.0f} h after" if r["avg_hours"] is not None else ""))
    cols = [
        {"fieldname": "plant", "label": _("Plant"), "fieldtype": "Link", "options": "Warehouse", "width": 150},
        {"fieldname": "plant_manager", "label": _("Plant Manager"), "fieldtype": "Data", "width": 180},
        {"fieldname": "rate", "label": _("On-time rate %"), "fieldtype": "Percent", "width": 110},
        {"fieldname": "due", "label": _("Days due"), "fieldtype": "Int", "width": 80},
        {"fieldname": "on_time", "label": _("On time"), "fieldtype": "Int", "width": 75},
        {"fieldname": "late", "label": _("Late"), "fieldtype": "Int", "width": 65},
        {"fieldname": "missed", "label": _("Not closed"), "fieldtype": "Int", "width": 85},
        {"fieldname": "by_cover", "label": _("Closed by cover"), "fieldtype": "Int", "width": 110},
        {"fieldname": "avg_close", "label": _("Average close time"), "fieldtype": "Data", "width": 140},
    ]
    due = sum(r["due"] for r in rows)
    ok = sum(r["on_time"] for r in rows)
    msg = (_("On time = closed before {0}:00 the next day. All plants: {1} of {2} days on time ({3}%).")
           .format(ON_TIME_BY_HOUR, ok, due, round(100.0 * ok / due, 1) if due else 0))
    chart = {"data": {"labels": [r["plant"].replace(" - SCL", "") for r in rows],
                      "datasets": [{"name": _("On-time %"), "values": [r["rate"] for r in rows]}]},
             "type": "bar", "colors": ["#2e7d32"]} if due else None
    return cols, rows, msg, chart

"""Patch 0087 -- reconciliation tracking gaps.

1. Plant day close: each Plant Manager confirms yesterday's money by 11:00 (reminder), missing closes go to
   Treasury + Head of Finance at 15:00, and appear on the daily dashboard and the Monday pack.
2. Statement import alert: on working days at 11:00, accounts / provider reports not imported up to the last
   working day are sent to Treasury + Head of Finance (the daily match is blind without them).
"""
from __future__ import annotations

from collections import defaultdict

import frappe
from frappe.utils import add_days, getdate, today

CLOSE = "Sungas Plant Day Close"
CASE = "Sungas Reconciliation Case"
OPEN = ["Open", "Investigating", "Awaiting approval"]
DESK = "Treasury and Plant Cash Control"
HOF = "LPG Head of Finance"


def close_plants() -> list[str]:
    """Plants on the account-officer register that have a Plant Manager."""
    from sungas.lpg_fill import plant_managers

    return sorted(p for p in frappe.get_all("Sungas Account Officer", pluck="plant") if plant_managers(p))


def snapshot(plant: str, user: str) -> dict:
    cases = frappe.get_all(CASE, filters={"plant": plant, "status": ["in", OPEN]},
                           fields=["assigned_to", "due_date"])
    mine = [c for c in cases if c.assigned_to == user]
    late = [c for c in mine if c.due_date and getdate(c.due_date) < getdate(today())]
    return {"open_cases": len(cases), "cases_with_me": len(mine), "overdue_with_me": len(late)}


def closed_on(day) -> set[str]:
    return set(frappe.get_all(CLOSE, filters={"close_date": getdate(day)}, pluck="plant"))


def missing(day=None) -> list[str]:
    day = getdate(day or add_days(today(), -1))
    done = closed_on(day)
    return [p for p in close_plants() if p not in done]


def missed_between(frm, to) -> dict[str, list]:
    frm, to = getdate(frm), getdate(to)
    done = defaultdict(set)
    for r in frappe.get_all(CLOSE, filters={"close_date": ["between", [frm, to]]}, fields=["plant", "close_date"]):
        done[r.plant].add(getdate(r.close_date))
    out = {}
    for p in close_plants():
        days, d = [], frm
        while d <= to:
            if d not in done[p]:
                days.append(d)
            d = add_days(d, 1)
        if days:
            out[p] = days
    return out


def _ring(users, subject, message, docname=None):
    from sungas.utils.bell import ring

    ring([u for u in users if u and u not in ("Administrator", "Guest")], subject, message, CLOSE, docname)


def remind():
    """11:00 -- Plant Managers who have not closed yesterday."""
    from sungas.lpg_fill import plant_managers

    day = add_days(today(), -1)
    for p in missing(day):
        _ring(plant_managers(p), f"Close {p.replace(' - SCL', '')} for {day}",
              "Open Plant Day Close, check your open reconciliation cases and confirm yesterday's money.")


def escalate_missing():
    """15:00 -- plants still not closed for yesterday -> Treasury desk + Head of Finance."""
    from sungas.lpg_fill import role_users

    day = add_days(today(), -1)
    miss = missing(day)
    if miss:
        _ring(role_users([DESK, HOF]), f"Day not closed: {len(miss)} Plant Manager(s) have not done Close My Day for {day}",
              "Plants: " + ", ".join(p.replace(" - SCL", "") for p in miss))


def check_imports():
    """11:00 on working days -- statements / provider reports not imported up to the last working day."""
    if getdate(today()).weekday() >= 5:
        return
    from sungas.lpg_fill import role_users
    from sungas.recon_pack import freshness

    late = freshness()
    if late:
        _ring(role_users([DESK, HOF]), f"Import {len(late)} statement(s) / report(s) before today's match",
              "; ".join(f"{x['what']} (latest {x['last'] or 'never'})" for x in late[:15]))


ON_TIME_BY_HOUR = 15  # a day is closed on time if confirmed before 15:00 the next day (when Finance is told)


def scorecard(month=None, upto=None) -> list[dict]:
    """Patch 0087a -- per plant for the month: days due, closed on time / late, not closed, on-time rate."""
    from frappe.utils import get_first_day, get_last_day, get_datetime
    from sungas.lpg_fill import plant_managers

    first = getdate(get_first_day(month or today()))
    last = min(getdate(get_last_day(first)), getdate(upto or add_days(today(), -1)))
    began = frappe.db.sql(f"select min(close_date) from `tab{CLOSE}`")[0][0]
    start = max(first, getdate(began)) if began else None
    closes = {}
    if start and start <= last:
        for r in frappe.get_all(CLOSE, filters={"close_date": ["between", [start, last]]},
                                fields=["plant", "close_date", "confirmed_on", "plant_manager"]):
            closes[(r.plant, getdate(r.close_date))] = r
    out = []
    for p in close_plants():
        pms = plant_managers(p)
        row = {"plant": p, "plant_manager": ", ".join(frappe.db.get_value("User", u, "full_name") or u for u in pms),
               "due": 0, "on_time": 0, "late": 0, "missed": 0, "by_cover": 0, "rate": 0.0, "avg_hours": None}
        hours = []
        d = start
        while start and d <= last:
            row["due"] += 1
            c = closes.get((p, d))
            if not c:
                row["missed"] += 1
            else:
                cutoff = get_datetime(f"{add_days(d, 1)} {ON_TIME_BY_HOUR:02d}:00:00")
                at = get_datetime(c.confirmed_on)
                row["on_time" if at <= cutoff else "late"] += 1
                hours.append((at - get_datetime(f"{add_days(d, 1)} 00:00:00")).total_seconds() / 3600)
                if c.plant_manager not in pms:
                    row["by_cover"] += 1
            d = add_days(d, 1)
        if row["due"]:
            row["rate"] = round(100.0 * row["on_time"] / row["due"], 1)
        if hours:
            row["avg_hours"] = round(sum(hours) / len(hours), 1)
        out.append(row)
    return sorted(out, key=lambda r: (r["rate"], r["plant"]))

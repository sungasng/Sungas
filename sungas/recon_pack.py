"""Reconciliation Stage 4 (patch 0085): daily dashboard data, legacy-account use, statement freshness and the Monday
pack for the Head of Finance (case ageing, closed cases, legacy-account use, refunds released and signed by the same
person)."""
from __future__ import annotations

from collections import defaultdict

import frappe
from frappe.utils import add_days, date_diff, fmt_money, getdate, today

CASE = "Sungas Reconciliation Case"
OPEN = ["Open", "Investigating", "Awaiting approval"]
RULE_COL = {"R1": "r1", "R2": "r2", "R3": "r3", "R4": "r4", "R5": "own", "R6": "own", "R7": "own", "R8": "own",
            "R9": "own"}  # 0087c: own-account checks
BUCKETS = (("0-2 days", 0, 2), ("3-5 days", 3, 5), ("6-10 days", 6, 10), ("Over 10 days", 11, 10**6))


def bucket(age: int) -> str:
    return next(b for b, lo, hi in BUCKETS if lo <= age <= hi)


def daily_rows(on=None):
    on = getdate(on or add_days(today(), -1))
    rows = defaultdict(lambda: {"open": 0, "overdue": 0, "oldest": 0, "r1": 0, "r2": 0, "r3": 0, "r4": 0, "own": 0,
                                "awaiting": 0, "open_amount": 0.0, "unmatched": 0.0, "unmatched_lines": 0})
    for c in frappe.get_all(CASE, filters={"status": ["in", OPEN]},
                            fields=["plant", "rule", "status", "case_date", "due_date", "difference"]):
        r = rows[c.plant or "(no plant)"]
        r["open"] += 1
        r[RULE_COL[c.rule[:2]]] += 1
        r["awaiting"] += c.status == "Awaiting approval"
        r["overdue"] += bool(c.due_date and getdate(c.due_date) < getdate(today()))
        r["oldest"] = max(r["oldest"], date_diff(today(), c.case_date) if c.case_date else 0)
        r["open_amount"] += abs(c.difference or 0)
    for e in frappe.db.sql("""select ifnull(plant, '(no plant)') plant, count(*) n, sum(amount) amt
            from `tabSungas Bank Event` where direction = 'Credit' and match_status = 'Unmatched'
            and kind in ('Transfer in', 'Card settlement', 'Squad payout') and posting_date <= %s
            group by ifnull(plant, '(no plant)')""", on, as_dict=True):
        rows[e.plant]["unmatched"] += e.amt or 0
        rows[e.plant]["unmatched_lines"] += e.n
    from sungas.recon_close import close_plants, closed_on

    need, done = set(close_plants()), closed_on(on)
    for p in need:
        rows[p]
    out = [{"plant": p, **v, "day_closed": ("Yes" if p in done else "No") if p in need else ""} for p, v in rows.items()]
    return sorted(out, key=lambda r: (-r["overdue"], -r["open"], r["plant"]))


def freshness():
    """Accounts / providers whose latest imported line is older than the last working day."""
    last_wd = getdate(today())
    while True:
        last_wd = add_days(last_wd, -1)
        if getdate(last_wd).weekday() < 5:
            break
    out = []
    from sungas.recon_accounts import TIERS, default_tier

    for a in frappe.get_all("Sungas Collection Account", filters={"status": ["!=", "Retired"]},
                            fields=["name", "bank", "check_tier", "account_type", "status"]):
        # 0087c: covered-up-to = latest statement period or line; due by the account's tier (A daily, B weekly, C monthly)
        last = max([x for x in (
            frappe.db.sql("""select max(period_to) from `tabSungas Statement Import` where collection_account = %s
                             and status = 'Imported'""", a.name)[0][0],
            frappe.db.sql("select max(posting_date) from `tabSungas Bank Event` where collection_account = %s",
                          a.name)[0][0]) if x], default=None)
        tier = a.check_tier or default_tier(a.account_type, a.status)
        due = getdate(last_wd) if TIERS[tier] == 1 else add_days(getdate(today()), -TIERS[tier])
        if not last or getdate(last) < getdate(due):  # 0087: never imported counts as late too
            out.append({"what": f"{a.bank} {a.name} ({tier.split()[1].lower()})", "last": last})
    for p in frappe.get_all("Sungas Payment Provider", filters={"enabled": 1}, pluck="name"):
        last = frappe.db.sql("select max(txn_date) from `tabSungas Provider Transaction` where provider = %s", p)[0][0]
        if last and getdate(last) < getdate(last_wd):
            out.append({"what": f"{p} report", "last": last})
    return out


def legacy_rows(frm, to):
    accts = {a.name: a for a in frappe.get_all("Sungas Collection Account", or_filters={
        "status": "Legacy", "account_type": "Multi-plant"}, fields=["name", "bank", "status", "account_type"])}
    if not accts:
        return []
    plants = defaultdict(list)
    for p in frappe.get_all("Sungas Collection Account Plant", filters={"parent": ["in", list(accts)]},
                            fields=["parent", "plant"]):
        plants[p.parent].append(p.plant.replace(" - SCL", ""))
    rows = frappe.db.sql("""select collection_account acct, ifnull(nullif(payer_name, ''), '(payer not shown)') payer,
            count(*) n, sum(amount) amt, min(posting_date) first, max(posting_date) last
        from `tabSungas Bank Event` where direction = 'Credit' and kind = 'Transfer in'
        and collection_account in %s and posting_date between %s and %s
        group by collection_account, payer order by amt desc""", (tuple(accts), frm, to), as_dict=True)
    return [{"payer": r.payer, "account": r.acct, "bank": accts[r.acct].bank, "status": accts[r.acct].status,
             "plants": ", ".join(plants[r.acct]), "transfers": r.n, "amount": r.amt, "first": r.first, "last": r.last}
            for r in rows]


def same_person_refunds(frm, to):
    return frappe.get_all("Sungas Provider Refund", filters={"same_person": 1, "refund_date": ["between", [frm, to]]},
                          fields=["name", "provider", "refund_date", "amount", "released_by", "plant", "reference"],
                          order_by="refund_date")


def ageing():
    t = defaultdict(lambda: defaultdict(lambda: [0, 0.0]))
    for c in frappe.get_all(CASE, filters={"status": ["in", OPEN]}, fields=["rule", "case_date", "difference"]):
        b = bucket(date_diff(today(), c.case_date) if c.case_date else 0)
        t[c.rule][b][0] += 1
        t[c.rule][b][1] += abs(c.difference or 0)
    return t


# ---------------------------------------------------------------- Monday pack

def _table(head, rows):
    th = "".join(f"<th style='text-align:left;padding:4px 8px;border-bottom:1px solid #ccc'>{h}</th>" for h in head)
    tr = "".join("<tr>" + "".join(f"<td style='padding:4px 8px;border-bottom:1px solid #eee'>{c}</td>" for c in r) + "</tr>"
                 for r in rows)
    return f"<table style='border-collapse:collapse;font-size:13px'><tr>{th}</tr>{tr}</table>"


def pack_html():
    frm, to = add_days(today(), -7), add_days(today(), -1)
    m = lambda v: fmt_money(v or 0, currency="NGN")  # noqa: E731
    parts = [f"<h3>Bank &amp; POS reconciliation — week {frm} to {to}</h3>"]
    ag = ageing()
    heads = [b for b, *_ in BUCKETS]
    rows = [[rule] + [f"{ag[rule][b][0]} ({m(ag[rule][b][1])})" if ag[rule][b][0] else "–" for b in heads]
            for rule in sorted(ag)]
    parts += ["<h4>1. Open cases by age</h4>", _table(["Exception"] + heads, rows) if rows else "<p>No open cases.</p>"]
    over = frappe.get_all(CASE, filters={"status": ["in", OPEN], "due_date": ["<", today()]},
                          fields=["name", "rule", "plant", "difference", "assigned_to", "due_date"], order_by="due_date",
                          limit=30)
    parts += ["<h4>2. Overdue cases</h4>", _table(["Case", "Exception", "Plant", "Difference", "With", "Due"],
              [[o.name, o.rule, o.plant or "", m(o.difference), o.assigned_to or "desk", o.due_date] for o in over])
              if over else "<p>None.</p>"]
    closed = frappe.get_all(CASE, filters={"status": ["in", ["Cleared", "Written off"]],
                            "modified": ["between", [f"{frm} 00:00:00", f"{to} 23:59:59"]]},
                            fields=["name", "rule", "status", "resolution", "difference", "resolved_by", "approved_by"])
    wo = [c for c in closed if c.status == "Written off"]
    parts += [f"<h4>3. Closed last week: {len(closed)} (written off: {len(wo)}, {m(sum(abs(c.difference or 0) for c in wo))})</h4>",
              _table(["Case", "Exception", "Resolution", "Difference", "Put up by", "Approved by"],
                     [[c.name, c.rule, c.resolution or "", m(c.difference), c.resolved_by or "system",
                       c.approved_by or "matched"] for c in wo]) if wo else ""]
    leg = legacy_rows(frm, to)
    parts += [f"<h4>4. Transfers into legacy / shared accounts: {sum(r['transfers'] for r in leg)} "
              f"({m(sum(r['amount'] or 0 for r in leg))})</h4>",
              _table(["Payer", "Account", "Plants on it", "Transfers", "Amount", "Last"],
                     [[r["payer"], f"{r['bank']} {r['account']}", r["plants"], r["transfers"], m(r["amount"]), r["last"]]
                      for r in leg[:20]]) if leg else "<p>None.</p>"]
    sp = same_person_refunds(frm, to)
    parts += [f"<h4>5. Refunds released and signed off by the same person: {len(sp)}</h4>",
              _table(["Refund", "Provider", "Date", "Amount", "Person", "Plant"],
                     [[r.name, r.provider, r.refund_date, m(r.amount), r.released_by, r.plant or ""] for r in sp])
              if sp else "<p>None.</p>"]
    from sungas.recon_close import missed_between

    miss = missed_between(frm, to)
    parts += [f"<h4>6. Plant days not closed by the Plant Manager: {sum(len(v) for v in miss.values())}</h4>",
              _table(["Plant", "Days not closed", "Dates"],
                     [[p.replace(" - SCL", ""), len(d), ", ".join(str(x)[5:] for x in d)] for p, d in
                      sorted(miss.items(), key=lambda kv: -len(kv[1]))]) if miss else "<p>Every plant closed every day.</p>"]
    fr = freshness()
    parts += ["<h4>7. Statements or reports not imported up to the last working day</h4>",
              _table(["Account / report", "Latest line"], [[f["what"], f["last"]] for f in fr]) if fr else "<p>All up to date.</p>"]
    return "".join(parts)


def pack_recipients():
    from sungas.lpg_fill import role_users
    users = role_users(["LPG Head of Finance", "Treasury and Plant Cash Control", "Internal Control"])
    return [e for e in (frappe.db.get_value("User", u, "email") for u in users if u not in ("Administrator", "Guest")) if e]


def send_pack():
    to = pack_recipients()
    if to:
        frappe.sendmail(recipients=to, subject=f"Sungas reconciliation — Monday pack {today()}", message=pack_html(),
                        reference_doctype=CASE)
    return len(to)


@frappe.whitelist(methods=["POST"])
def send_pack_now() -> int:
    if not set(frappe.get_roles()) & {"LPG Head of Finance", "Treasury and Plant Cash Control", "System Manager"}:
        frappe.throw("Only the Head of Finance or the Treasury desk can send the pack.", frappe.PermissionError)
    return send_pack()

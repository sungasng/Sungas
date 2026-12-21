"""Reconciliation Stage 3 (patch 0084): R2 payouts (charges and refunds netted), R3 transfers (Session ID digits or
payer name, then daily totals per plant), R4 cash deposits, R1 card differences -> Bank Reconciliation Cases.
Re-running is safe: a case is keyed by rule + item, and a case whose item now matches clears itself."""
from __future__ import annotations

import re
from collections import defaultdict
from datetime import date, timedelta

CASE = "Sungas Reconciliation Case"
TOL = 0.009
CHARGE_TOL = 1.0
PAYOUT_KINDS = ("Squad payout", "Card settlement", "Card bulk settlement")
TRANSFER_RE = re.compile(r"transfer|bank|virtual|ussd", re.I)
CARD_RE = re.compile(r"card|pos|terminal", re.I)
HOF, IC = "LPG Head of Finance", "Internal Control"
RULES = {  # rule: (owner, working days to clear, escalates to)
    "Card sales check: card sales differ": ("Account officer", 2, (HOF,)),
    "Card payout check: payout missing or short": ("Account officer", 3, (HOF,)),
    "Card payout check: charge differs from agreed rate": ("Account officer", 5, (HOF,)),
    "Transfer check: transfer with no bank credit": ("Plant Manager", 1, (HOF,)),
    "Transfer check: bank credit with no sale": ("Account officer", 5, (HOF,)),
    "Cash deposit check: deposit missing or differs": ("Plant Manager", 1, (HOF, IC)),
    # 0087c -- no loss hidden between our own accounts (sungas.recon_accounts)
    "Statement gap check: gap or balance jump": ("Treasury desk", 1, (HOF,)),
    "Own-transfer check: transfer not received": ("Treasury desk", 1, (HOF, IC)),
    "Own-transfer check: plant sweep missing": ("Treasury desk", 1, (HOF,)),
    "Payment posting check: payment out not in ERPNext": ("Treasury desk", 2, (HOF, IC)),
    "Bank balance check: bank and ledger differ": ("Treasury desk", 3, (HOF,)),
    "Unknown account check: own account not in register": ("Treasury desk", 2, (HOF,)),
}


def add_working_days(d: date, n: int) -> date:
    while n > 0:
        d += timedelta(days=1)
        n -= d.weekday() < 5
    return d


def _tokens(s):
    return {t for t in re.sub(r"[^a-z ]", " ", (s or "").lower()).split() if len(t) > 2}


def name_matches(typed: str, payer: str) -> bool:
    a, b = _tokens(typed), _tokens(payer)
    return bool(a) and (len(a & b) >= 2 or (len(a) == 1 and a <= b))


def match_transfer(inv: dict, events: list[dict]):
    """inv: amount, date, ref (last 6 of Session ID), payer. events: unmatched transfer-in credits."""
    ref = re.sub(r"\D", "", inv.get("ref") or "")
    for e in events:
        if abs(e["amount"] - inv["amount"]) > TOL or abs((e["posting_date"] - inv["date"]).days) > 1:
            continue
        if ref and len(ref) >= 4 and (e.get("session_id") or "").endswith(ref):
            return e
        if inv.get("payer") and name_matches(inv["payer"], e.get("payer_name") or e.get("description") or ""):
            return e
    return None


def match_deposit(dep: dict, events: list[dict]):
    """Teller number or deposit agent reference in the narration first; else the only credit of that amount."""
    window = [e for e in events if dep["date"] <= e["posting_date"] <= dep["date"] + timedelta(days=3)]
    refs = [r.strip().upper() for r in (dep.get("teller_no"), dep.get("agent_ref")) if r and len(r.strip()) >= 4]
    for e in window:
        text = f"{e.get('description') or ''} {e.get('reference') or ''}".upper()
        if refs and any(r in text for r in refs):
            return e
    same = [e for e in window if abs(e["amount"] - dep["amount"]) <= TOL]
    return same[0] if len(same) == 1 else None


def payout_result(gross, refunds, actual, agreed):
    """-> (rule or None, expected payout, difference). agreed None = no rate set."""
    if agreed is None:
        return None, None, None
    expected = round(gross - refunds - agreed, 2)
    diff = round(expected - actual, 2)
    if actual <= TOL and expected > TOL:
        return "Card payout check: payout missing or short", expected, diff
    if diff > CHARGE_TOL:
        return "Card payout check: payout missing or short", expected, diff
    if diff < -CHARGE_TOL:
        return "Card payout check: charge differs from agreed rate", expected, diff
    return None, expected, diff


def charge(amount, rate, cap):
    c = amount * (rate or 0) / 100
    return min(c, cap) if cap else c


# ---------------------------------------------------------------- Frappe side

from sungas.recon_accounts import AccountChecks  # noqa: E402


class Run(AccountChecks):
    def __init__(self, frm, to):
        import frappe
        from frappe.utils import getdate, today
        self.f, self.fd, self.td, self.today = frappe, getdate(frm), getdate(to), getdate(today())
        self.found, self.checked, self.log = {}, set(), defaultdict(int)
        self.officers = {}

    # helpers
    def officer_user(self, plant):
        if not plant:
            return None
        if plant not in self.officers:
            f = self.f
            row = f.db.get_value("Sungas Account Officer", plant, ["account_officer", "cover_officer"], as_dict=True) or {}
            emp = row.get("account_officer") or row.get("cover_officer")
            self.officers[plant] = f.db.get_value("Employee", emp, "user_id") if emp else None
        return self.officers[plant]

    def pm_user(self, plant):
        from sungas.lpg_fill import plant_managers
        return (plant_managers(plant) or [None])[0] if plant else None

    def exception(self, key, rule, item_date, **kw):
        self.checked.add(key)
        self.found[key] = dict(rule=rule, case_date=item_date, **kw)

    def ok(self, key):
        self.checked.add(key)

    def mark(self, events, doctype, name):
        for e in events:
            self.f.db.set_value("Sungas Bank Event", e["name"], {"match_status": "Matched", "matched_doctype": doctype,
                                                               "matched_name": name}, update_modified=False)

    # R1
    def r1(self):
        from sungas.sungas.report.card_sales_vs_provider.card_sales_vs_provider import build
        for r in build({"from_date": self.fd, "to_date": self.td}):
            if not r.get("till"):
                continue
            key = f"R1|{r['till']}|{r['date']}"
            if r["status"] == "Difference":
                self.exception(key, "Card sales check: card sales differ", r["date"], plant=r["plant"], expected=r["erp_card"],
                               actual=r["provider"], difference=r["difference"], source_doctype="POS Profile",
                               source_name=r["till"], detail=f"Terminal(s) {r['terminals']}: ERPNext card sales "
                               f"{r['erp_card']:,.2f}, provider report {r['provider']:,.2f}.")
            elif r["status"] == "Matched":
                self.ok(key)

    # R2
    def r2(self):
        f = self.f
        for p in f.get_all("Sungas Payment Provider", filters={"enabled": 1, "settlement_days": [">", 0]},
                           fields=["name", "settlement_days", "charge_rate_pct", "charge_cap", "payout_scope"]):
            accts = f.get_all("Sungas Collection Account", filters={"provider": p.name}, pluck="name")
            methods = ["Card"] + (["Transfer"] if p.payout_scope == "Card and transfers" else [])
            txns = f.get_all("Sungas Provider Transaction", fields=["txn_date", "amount"], filters={
                "provider": p.name, "method": ["in", methods], "txn_date": ["between", [self.fd - timedelta(days=7), self.td]]})
            if not txns or not accts:
                self.log[f"R2 {p.name}: no report lines or no settlement account"] += 1
                continue
            gross, agreed = defaultdict(float), defaultdict(float)
            for t in txns:
                s = add_working_days(t.txn_date, p.settlement_days)
                gross[s] += t.amount
                agreed[s] += charge(t.amount, p.charge_rate_pct, p.charge_cap)
            refunds = defaultdict(float)
            for r in f.get_all("Sungas Provider Refund", filters={"provider": p.name},
                               fields=["refund_date", "settlement_date", "amount"]):
                refunds[r.settlement_date or add_working_days(r.refund_date, p.settlement_days)] += r.amount
            for s in sorted(gross):
                if not (self.fd <= s <= self.td) or add_working_days(s, 1) > self.today:
                    continue
                evs = f.get_all("Sungas Bank Event", fields=["name", "amount"], filters={
                    "collection_account": ["in", accts], "direction": "Credit", "kind": ["in", list(PAYOUT_KINDS)],
                    "value_date": s})
                actual = sum(e.amount for e in evs)
                rule, expected, diff = payout_result(gross[s], refunds[s], actual,
                                                     agreed[s] if p.charge_rate_pct is not None and p.charge_rate_pct > 0 else None)
                key = f"R2|{p.name}|{s}"
                if expected is None:
                    self.log[f"R2 {p.name}: set the agreed charge rate"] += 1
                    continue
                if rule:
                    self.exception(key, rule, s, provider=p.name, collection_account=accts[0], expected=expected,
                                   actual=actual, difference=diff, detail=(
                                       f"Sales {gross[s]:,.2f} less refunds {refunds[s]:,.2f} less agreed charges "
                                       f"{agreed[s]:,.2f} = {expected:,.2f} expected on {s}; {actual:,.2f} received."))
                else:
                    self.ok(key)
                    self.mark([{"name": e.name} for e in evs], "Sungas Payment Provider", p.name)

    # R3
    def r3(self):
        f = self.f
        modes = set(f.get_all("Sungas Payment Provider", filters={"transfer_mode_of_payment": ["is", "set"]},
                              pluck="transfer_mode_of_payment"))
        modes = modes or {m.name for m in f.get_all("Mode of Payment", fields=["name", "type"])
                          if m.type != "Cash" and TRANSFER_RE.search(m.name) and not CARD_RE.search(m.name)}
        if not modes:
            self.log["R3: no transfer Mode of Payment found"] += 1
            return
        invs = f.db.sql("""select pi.name, pi.posting_date d, prof.warehouse plant, sum(p.amount) amount,
                pi.sungas_transfer_ref ref, pi.sungas_payer_name payer
            from `tabPOS Invoice` pi join `tabSales Invoice Payment` p on p.parent = pi.name and p.parenttype = 'POS Invoice'
            join `tabPOS Profile` prof on prof.name = pi.pos_profile
            where pi.docstatus = 1 and pi.posting_date between %s and %s and p.mode_of_payment in %s
            group by pi.name""", (self.fd, self.td, tuple(modes)), as_dict=True)
        self.transfer_days = defaultdict(float)  # 0087c: used by the plant-sweep check
        for i in invs:
            self.transfer_days[(i.plant, i.d)] += float(i.amount or 0)
        evs = f.get_all("Sungas Bank Event", filters={"direction": "Credit", "kind": "Transfer in",
                        "posting_date": ["between", [self.fd - timedelta(days=1), self.td + timedelta(days=1)]]},
                        fields=["name", "amount", "posting_date", "session_id", "payer_name", "description", "plant",
                                "match_status", "matched_name"])
        free = [e for e in evs if e.match_status == "Unmatched"]
        credit = defaultdict(float)
        for e in evs:
            if e.plant and e.posting_date >= self.fd and e.posting_date <= self.td:
                credit[(e.posting_date, e.plant)] += e.amount
        for i in invs:
            if not (i.ref or i.payer):
                continue
            prior = next((e for e in evs if e.matched_name == i.name), None)
            e = prior or match_transfer({"amount": i.amount, "date": i.d, "ref": i.ref, "payer": i.payer}, free)
            if e:
                if not prior:
                    free.remove(e)
                    self.mark([e], "POS Invoice", i.name)
                if not e.plant:
                    credit[(i.d, i.plant)] += e.amount
        for t in f.db.sql("""select txn_date d, plant, sum(amount) amt from `tabSungas Provider Transaction`
                where method = 'Transfer' and plant is not null and txn_date between %s and %s
                group by txn_date, plant""", (self.fd, self.td), as_dict=True):
            credit[(t.d, t.plant)] += t.amt
        erp = defaultdict(float)
        for i in invs:
            erp[(i.d, i.plant)] += i.amount
        for (d, plant) in set(erp) | set(credit):
            if add_working_days(d, 1) > self.today:
                continue
            e_amt, c_amt = round(erp.get((d, plant), 0), 2), round(credit.get((d, plant), 0), 2)
            key = f"R3|{plant}|{d}"
            if abs(e_amt - c_amt) <= TOL:
                self.ok(key)
                continue
            rule = "Transfer check: transfer with no bank credit" if e_amt > c_amt else "Transfer check: bank credit with no sale"
            self.exception(key, rule, d, plant=plant, expected=e_amt, actual=c_amt, difference=round(e_amt - c_amt, 2),
                           detail=f"ERPNext transfers {e_amt:,.2f}; credits found for the plant {c_amt:,.2f} "
                           "(bank virtual accounts, provider report and transfers matched by Session ID or payer name).")

    # R4
    def r4(self):
        f = self.f
        gl = {a.gl_account: a.name for a in f.get_all("Sungas Collection Account", filters={"gl_account": ["is", "set"]},
                                                      fields=["name", "gl_account"])}
        for d in f.get_all("Sungas Bank Deposit", filters={"docstatus": 1, "status": ["in", ["In Transit", "Banked"]],
                           "deposit_date": ["between", [self.fd, self.td]]},
                           fields=["name", "plant", "deposit_date", "amount_banked", "bank_account", "teller_no",
                                   "deposit_agent_reference", "plant_manager"]):
            acct = gl.get(d.bank_account)
            key = f"R4|{d.name}"
            if not acct:
                self.log["R4: deposit bank GL not linked to a collection account"] += 1
                continue
            already = f.db.get_value("Sungas Bank Event", {"matched_name": d.name}, ["name", "amount"], as_dict=True)
            if already:
                self.ok(key) if abs(already.amount - d.amount_banked) <= TOL else self.exception(
                    key, "Cash deposit check: deposit missing or differs", d.deposit_date, plant=d.plant, collection_account=acct,
                    expected=d.amount_banked, actual=already.amount, difference=d.amount_banked - already.amount,
                    source_doctype="Sungas Bank Deposit", source_name=d.name, assign=d.plant_manager,
                    detail="The bank credit for this deposit differs from the amount banked.")
                continue
            evs = f.get_all("Sungas Bank Event", filters={"collection_account": acct, "direction": "Credit",
                            "match_status": "Unmatched", "posting_date": ["between", [d.deposit_date, d.deposit_date + timedelta(days=3)]]},
                            fields=["name", "amount", "posting_date", "description", "reference"])
            e = match_deposit({"amount": d.amount_banked, "date": d.deposit_date, "teller_no": d.teller_no,
                               "agent_ref": d.deposit_agent_reference}, evs)
            if e and abs(e.amount - d.amount_banked) <= TOL:
                self.mark([e], "Sungas Bank Deposit", d.name)
                self.ok(key)
            elif add_working_days(d.deposit_date, 1) <= self.today:
                self.exception(key, "Cash deposit check: deposit missing or differs", d.deposit_date, plant=d.plant,
                               collection_account=acct, expected=d.amount_banked, actual=e.amount if e else 0,
                               difference=d.amount_banked - (e.amount if e else 0), source_doctype="Sungas Bank Deposit",
                               source_name=d.name, assign=d.plant_manager,
                               detail=("A credit with the teller / agent reference has a different amount." if e else
                                       "No bank credit found for this deposit within 3 days."))

    # cases
    def save_cases(self):
        f = self.f
        opened = cleared = 0
        for key, x in self.found.items():
            name = f.db.get_value(CASE, {"case_key": key}, ["name", "status"], as_dict=True)
            if name and name.status in ("Cleared", "Written off"):
                continue
            owner, days, esc = RULES[x["rule"]]
            if name:
                f.db.set_value(CASE, name.name, {k: x.get(k) for k in ("expected", "actual", "difference", "detail")})
                continue
            user = x.pop("assign", None) or (self.pm_user(x.get("plant")) if owner == "Plant Manager"
                                             else None if owner == "Treasury desk" else self.officer_user(x.get("plant")))
            doc = f.get_doc({"doctype": CASE, "case_key": key, "status": "Open", "owner_role": owner,
                             "assigned_to": user, "escalate_to": " + ".join(e.replace("LPG ", "") for e in esc),
                             "due_date": add_working_days(x["case_date"], days), **x})
            doc.flags.ignore_permissions = True
            doc.insert()
            opened += 1
            notify(doc, [user] if user else role_users(["Treasury and Plant Cash Control"]),
                   f"Reconciliation case: {x['rule']}")
        for c in f.get_all(CASE, filters={"status": ["not in", ["Cleared", "Written off"]],
                                          "case_key": ["in", list(self.checked - set(self.found)) or [""]]}, pluck="name"):
            doc = f.get_doc(CASE, c)
            doc.status, doc.resolution, doc.approved_on = "Cleared", "Matched on a later run", f.utils.now_datetime()
            doc.flags.recon_ok = doc.flags.ignore_permissions = True
            doc.save()
            cleared += 1
        return opened, cleared

    def go(self):
        for step in (self.tiers, self.r1, self.r2, self.r3, self.r4, self.r5, self.r6, self.r7, self.r8, self.r9):
            try:
                step()
            except Exception:
                self.f.log_error(title=f"Reconciliation {step.__name__}")
                self.log[f"{step.__name__.upper()} failed: see Error Log"] += 1
        opened, cleared = self.save_cases()
        return {"opened": opened, "cleared": cleared, "exceptions": len(self.found), "checked": len(self.checked),
                "notes": dict(self.log)}


def role_users(roles):
    from sungas.lpg_fill import role_users as ru
    return ru(roles)


def notify(doc, users, subject):
    from sungas.utils.bell import approval
    users = [u for u in users if u]
    if users:
        approval(users, subject, doc.get("detail") or "", doc.doctype, doc.name)


def notify_approvers(doc):
    import frappe
    users = [u for u in role_users(["Treasury and Plant Cash Control", HOF]) if u != frappe.session.user]
    notify(doc, users, f"Approve reconciliation case {doc.name}: {doc.resolution}")


def run(from_date, to_date):
    import frappe
    out = Run(from_date, to_date).go()
    frappe.db.commit()
    return out


def escalate():
    import frappe
    from frappe.utils import today
    for c in frappe.get_all(CASE, filters={"status": ["in", ["Open", "Investigating"]], "due_date": ["<", today()],
                                           "escalated_on": ["is", "not set"]}, fields=["name", "rule"]):
        doc = frappe.get_doc(CASE, c.name)
        notify(doc, role_users(list(RULES[c.rule][2])), f"Overdue reconciliation case: {c.rule}")
        frappe.db.set_value(CASE, c.name, "escalated_on", today())


def daily():
    """Scheduler: re-match the last 10 days (late reports, back-dated deposits), then escalate overdue cases."""
    from frappe.utils import add_days, today
    run(add_days(today(), -10), add_days(today(), -1))
    escalate()


def _desk_only():
    import frappe
    if not set(frappe.get_roles()) & {"Treasury and Plant Cash Control", HOF, "System Manager"}:
        frappe.throw("Only the Treasury and Plant Cash Control desk or the Head of Finance can do this.",
                     frappe.PermissionError)


def run_now(from_date, to_date):
    _desk_only()
    return run(from_date, to_date)


def add_to_register(code: str, kind: str, plant: str, provider: str | None = None, pos_profile: str | None = None):
    """Unknown Codes list: put a terminal / virtual account into the Payment Channel register."""
    import frappe
    _desk_only()
    field = "virtual_account" if kind == "Virtual account" else "terminal_id"
    if frappe.db.exists("Sungas Payment Channel", {field: code}):
        frappe.throw(f"{code} is already in the register.")
    doc = frappe.get_doc({"doctype": "Sungas Payment Channel", "channel_type": "Virtual account" if field == "virtual_account"
                          else "POS terminal", field: code, "plant": plant, "provider": provider,
                          "pos_profile": pos_profile, "status": "Active", "note": "Added from the Unknown Codes list"})
    doc.insert()
    for dt in ("Sungas Bank Event", "Sungas Provider Transaction"):
        if field in [df.fieldname for df in frappe.get_meta(dt).fields]:
            frappe.db.sql(f"update `tab{dt}` set plant = %s where {field} = %s and plant is null", (plant, code))
    return doc.name

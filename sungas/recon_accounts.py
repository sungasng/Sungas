"""Patch 0087c -- no loss hidden between our own accounts.

R5  statement continuity: each day's opening balance must equal the previous day's closing balance (gap / jump)
R6  own-account transfers: money out of one of our accounts must arrive in another within one working day;
    a plant swept-account plant with transfer sales must show a sweep within one working day
R7  every payment out is in ERPNext (Payment Entry / Journal Entry on the account's bank GL)
R8  statement balance = ERPNext bank GL balance (weekly proof per account)
R9  a 10-digit account number on our own-account transfers that is not in the register
Tiers: A daily (central / multi-plant), B weekly (plant accounts swept nightly), C monthly (legacy / retired).
"""
from __future__ import annotations

import re
from collections import Counter, defaultdict
from datetime import date, timedelta

OWN_KINDS = ("Internal transfer", "Plant sweep")
NOT_OUTFLOW = ("Charge", "Internal transfer", "Reversal", "Plant sweep")
TIERS = {"A Daily": 1, "B Weekly": 7, "C Monthly": 31}
ACCT_NO = re.compile(r"(?<!\d)(\d{10})(?!\d)")
TOL = 0.009


def default_tier(account_type: str | None, status: str | None) -> str:
    if status in ("Legacy", "Retired"):
        return "C Monthly"
    return "B Weekly" if account_type == "Plant" else "A Daily"


def signed(e) -> float:
    return e["amount"] if e["direction"] == "Credit" else -e["amount"]


def day_open_close(lines):
    """Opening / closing balance of a day's lines without knowing their order (None if not a single chain)."""
    pre = Counter(round(e["balance"] - signed(e), 2) for e in lines)
    post = Counter(round(e["balance"], 2) for e in lines)
    start, end = list((pre - post).elements()), list((post - pre).elements())
    if len(start) == 1 and len(end) == 1:
        return start[0], end[0]
    if not start and not end and lines:  # net zero day
        b = round(lines[0]["balance"] - signed(lines[0]), 2)
        return b, b
    return None


def gaps(lines_by_day: dict) -> list[tuple]:
    """[(day, expected opening, actual opening)] where a day does not start where the previous one ended."""
    out, prev = [], None
    for d in sorted(lines_by_day):
        oc = day_open_close(lines_by_day[d])
        if oc is None:
            prev = None
            continue
        if prev is not None and abs(prev - oc[0]) > TOL:
            out.append((d, prev, oc[0]))
        prev = oc[1]
    return out


def pair_internal(events, max_days=3):
    """Pair each own-account debit with a same-amount credit in a different account. -> (pairs, lone debits)."""
    credits = sorted([e for e in events if e["direction"] == "Credit"], key=lambda e: e["posting_date"])
    used, pairs, lone = set(), [], []
    for d in sorted([e for e in events if e["direction"] == "Debit"], key=lambda e: e["posting_date"]):
        hit = next((c for c in credits if c["name"] not in used and c["collection_account"] != d["collection_account"]
                    and abs(c["amount"] - d["amount"]) <= TOL
                    and 0 <= (c["posting_date"] - d["posting_date"]).days <= max_days), None)
        if hit:
            used.add(hit["name"])
            pairs.append((d, hit))
        else:
            lone.append(d)
    return pairs, lone


def match_outflows(debits, erp, days=3):
    """Bank debits vs ERPNext payments on the same GL: one-to-one by amount and date, then by day total.
    -> (matched [(debit, erp row or None)], unmatched debits)."""
    left, matched = list(erp), []
    rest = []
    for d in sorted(debits, key=lambda e: e["posting_date"]):
        hit = next((p for p in left if abs(p["amount"] - d["amount"]) <= TOL
                    and abs((p["date"] - d["posting_date"]).days) <= days), None)
        if hit:
            left.remove(hit)
            matched.append((d, hit))
        else:
            rest.append(d)
    by_day, erp_day = defaultdict(list), defaultdict(list)
    for d in rest:
        by_day[d["posting_date"]].append(d)
    for p in left:
        erp_day[p["date"]].append(p)
    unmatched = []
    for day, ds in by_day.items():
        ps = erp_day.get(day, [])
        if ps and abs(sum(x["amount"] for x in ds) - sum(p["amount"] for p in ps)) <= TOL:
            matched += [(d, ps[0]) for d in ds]  # e.g. a salary bulk payment posted as one journal
        else:
            unmatched += ds
    return matched, unmatched


def week_end(d: date) -> date:
    return d + timedelta(days=6 - d.weekday())


# ---------------------------------------------------------------- Frappe side (mixed into recon_match.Run)

def erp_outflows(f, gl, lo, hi) -> list[dict]:
    """Submitted Payment Entries paid from, and Journal Entry credits to, a bank GL between two dates."""
    rows = [dict(amount=r.amount, date=r.d, doctype="Payment Entry", name=r.name) for r in f.db.sql(
        """select name, posting_date d, paid_amount amount from `tabPayment Entry` where docstatus = 1
           and paid_from = %s and posting_date between %s and %s""", (gl, lo, hi), as_dict=True)]
    rows += [dict(amount=r.amount, date=r.d, doctype="Journal Entry", name=r.name) for r in f.db.sql(
        """select je.name, je.posting_date d, jea.credit_in_account_currency amount from `tabJournal Entry` je
           join `tabJournal Entry Account` jea on jea.parent = je.name where je.docstatus = 1
           and jea.account = %s and jea.credit_in_account_currency > 0 and je.posting_date between %s and %s""",
        (gl, lo, hi), as_dict=True)]
    return rows


def pending_payments(f, today_: date, add_working_days) -> list[dict]:
    """Bank debits not yet in ERPNext that are still inside the 2-working-day grace (tomorrow's R7 cases)."""
    out = []
    lo = today_ - timedelta(days=7)
    for a in f.get_all("Sungas Collection Account", filters={"status": ["!=", "Retired"], "gl_account": ["is", "set"]},
                       fields=["name", "bank", "gl_account"]):
        debits = [e for e in f.get_all("Sungas Bank Event", filters={
            "collection_account": a.name, "direction": "Debit", "kind": ["not in", NOT_OUTFLOW],
            "posting_date": [">=", lo], "match_status": ["!=", "Matched"]},
            fields=["name", "posting_date", "amount", "description", "collection_account"])]
        if not debits:
            continue
        _, unmatched = match_outflows(debits, erp_outflows(f, a.gl_account, lo - timedelta(days=7), today_))
        for d in unmatched:
            due = add_working_days(d["posting_date"], 2)
            if due >= today_ and not f.db.exists("Sungas Reconciliation Case", {"case_key": f"R7:{d['name']}"}):
                out.append({"account": f"{a.bank} {a.name}", "gl": a.gl_account, "date": d["posting_date"],
                            "amount": d["amount"], "narration": (d.get("description") or "")[:120], "case_on": due})
    return sorted(out, key=lambda r: (r["case_on"], -r["amount"]))


def payment_nudge():
    """12:00 working days -- Accounts get the bank payments still missing from ERPNext, before R7 opens cases."""
    import frappe
    from frappe.utils import getdate, today
    from sungas.recon_match import add_working_days, role_users

    t = getdate(today())
    if t.weekday() >= 5:
        return
    rows = pending_payments(frappe, t, add_working_days)
    if not rows:
        return
    users = role_users(["Accounts User", "Accounts Manager"])
    from sungas.utils.bell import ring

    total = sum(r["amount"] for r in rows)
    subject = f"Post {len(rows)} bank payment(s) in ERPNext (₦{total:,.2f}) before they become cases"
    ring(users, subject, "Payment Entry / Journal Entry on the bank GL, same amount and date. List e-mailed.",
         "Sungas Bank Event", None, any_subject_dedupe=True)
    head = "".join(f"<th style='text-align:left;padding:4px'>{h}</th>" for h in
                   ("Account", "Bank GL", "Paid on", "Amount", "Narration", "Becomes a case on"))
    body = "".join("<tr>" + "".join(f"<td style='padding:4px;border-top:1px solid #ddd'>{v}</td>" for v in (
        r["account"], r["gl"], r["date"], f"{r['amount']:,.2f}", frappe.utils.escape_html(r["narration"]), r["case_on"]))
        + "</tr>" for r in rows)
    emails = [e for e in (frappe.db.get_value("User", u, "email") for u in users) if e]
    if emails:
        frappe.sendmail(recipients=emails, subject=subject, message=(
            "<p>These payments left the bank but are not in ERPNext yet. Post each one as a Payment Entry or Journal "
            "Entry on the bank GL with the same amount and date. Anything still missing on the date shown becomes a "
            "payment posting check case for the Treasury desk.</p>"
            f"<table style='border-collapse:collapse;font-size:12px'><tr>{head}</tr>{body}</table>"))

class AccountChecks:
    def _accounts(self):
        if not hasattr(self, "_accts"):
            self._accts = self.f.get_all("Sungas Collection Account", filters={"status": ["!=", "Retired"]},
                                         fields=["name", "bank", "gl_account", "account_type", "status", "check_tier"])
        return self._accts

    def _events(self, filters, extra_days=4):
        return self.f.get_all("Sungas Bank Event", filters={
            "posting_date": ["between", [self.fd - timedelta(days=extra_days), self.td + timedelta(days=extra_days)]],
            **filters}, fields=["name", "collection_account", "posting_date", "direction", "amount", "balance", "kind",
                                "plant", "match_status", "description"])

    def r5(self):
        for a in self._accounts():
            by_day = defaultdict(list)
            for e in self._events({"collection_account": a.name}):
                if e.balance is not None:
                    by_day[e.posting_date].append(e)
            for d in by_day:
                if self.fd <= d <= self.td:
                    self.ok(f"R5:{a.name}:{d}")
            for d, exp, act in gaps(by_day):
                if self.fd <= d <= self.td:
                    self.exception(f"R5:{a.name}:{d}", "Statement gap check: gap or balance jump", d, collection_account=a.name,
                                   expected=exp, actual=act, difference=round(act - exp, 2), assign=None,
                                   detail=f"{a.bank} {a.name}: the day opens at {act:,.2f} but the last imported day "
                                          f"closed at {exp:,.2f}. Import the missing statement lines.")

    def r6(self):
        from sungas.recon_match import add_working_days
        evs = [e for e in self._events({"kind": ["in", OWN_KINDS]}) if e.match_status != "Matched"]
        pairs, lone = pair_internal(evs)
        for dr, cr in pairs:
            self.mark([dr], "Sungas Bank Event", cr.name)
            self.mark([cr], "Sungas Bank Event", dr.name)
            self.ok(f"R6:{dr.name}")
        for dr in lone:
            key = f"R6:{dr.name}"
            if not (self.fd <= dr.posting_date <= self.td):
                continue
            if add_working_days(dr.posting_date, 1) >= self.today:
                self.ok(key)
                continue
            self.exception(key, "Own-transfer check: transfer not received", dr.posting_date, assign=None,
                           collection_account=dr.collection_account, expected=dr.amount, actual=0, difference=-dr.amount,
                           detail=f"{dr.amount:,.2f} left {dr.collection_account} on {dr.posting_date} to one of our "
                                  "accounts and has not arrived in any imported statement. Import the receiving "
                                  f"account's statement or explain. ({(dr.description or '')[:120]})")
        self._sweeps()

    def _sweeps(self):
        """Tier B: a plant account plant with transfer sales must show its nightly sweep within one working day."""
        from sungas.recon_match import add_working_days
        f = self.f
        plants = {r.plant for r in f.get_all("Sungas Collection Account Plant", fields=["plant", "parent"])
                  if r.parent in {a.name for a in self._accounts() if a.account_type == "Plant"}}
        if not plants or not getattr(self, "transfer_days", None):
            return
        swept = {(e.plant, e.posting_date) for e in self._events({"kind": "Plant sweep", "direction": "Credit"})}
        for (plant, d), amount in self.transfer_days.items():
            if plant not in plants or not (self.fd <= d <= self.td) or add_working_days(d, 1) >= self.today:
                continue
            key = f"R6S:{plant}:{d}"
            nxt = add_working_days(d, 1)
            if any((plant, x) in swept for x in (d, d + timedelta(days=1), nxt)):
                self.ok(key)
            else:
                self.exception(key, "Own-transfer check: plant sweep missing", d, plant=plant, expected=amount, actual=0,
                               difference=-amount, assign=None,
                               detail=f"{plant} took {amount:,.2f} in transfers on {d} but no sweep from its account "
                                      "reached a main account by the next working day.")

    def r7(self):
        from sungas.recon_match import add_working_days
        f = self.f
        for a in self._accounts():
            debits = [e for e in self._events({"collection_account": a.name, "direction": "Debit",
                                               "kind": ["not in", NOT_OUTFLOW]}) if e.match_status != "Matched"]
            if not debits:
                continue
            if not a.gl_account:
                self.log[f"R7: {a.name} has no bank GL linked"] += 1
                continue
            erp = erp_outflows(f, a.gl_account, self.fd - timedelta(days=7), self.td + timedelta(days=7))
            matched, unmatched = match_outflows(debits, erp)
            for d, p in matched:
                self.mark([d], p["doctype"], p["name"])
                self.ok(f"R7:{d.name}")
            for d in unmatched:
                key = f"R7:{d.name}"
                if not (self.fd <= d.posting_date <= self.td) or add_working_days(d.posting_date, 2) >= self.today:
                    continue
                self.exception(key, "Payment posting check: payment out not in ERPNext", d.posting_date, collection_account=a.name,
                               expected=0, actual=d.amount, difference=-d.amount, assign=None,
                               detail=f"{d.amount:,.2f} left {a.bank} {a.name} on {d.posting_date} with no matching "
                                      f"Payment Entry or Journal Entry on {a.gl_account}: {(d.description or '')[:140]}")

    def r8(self):
        f = self.f
        for a in self._accounts():
            if not a.gl_account:
                continue
            by_day = defaultdict(list)
            for e in self._events({"collection_account": a.name}, extra_days=0):
                if e.balance is not None:
                    by_day[e.posting_date].append(e)
            weeks = defaultdict(list)
            for d in by_day:
                weeks[week_end(d)].append(d)
            for wk, days in weeks.items():
                d = max(days)
                oc = day_open_close(by_day[d])
                if oc is None:
                    continue
                gl = f.db.sql("""select coalesce(sum(debit - credit), 0) from `tabGL Entry` where account = %s
                                 and posting_date <= %s and is_cancelled = 0""", (a.gl_account, d))[0][0] or 0
                key = f"R8:{a.name}:{wk}"
                diff = round(oc[1] - float(gl), 2)
                if abs(diff) <= TOL:
                    self.ok(key)
                else:
                    self.exception(key, "Bank balance check: bank and ledger differ", d, collection_account=a.name,
                                   expected=float(gl), actual=oc[1], difference=diff, assign=None,
                                   detail=f"{a.bank} {a.name} closed {d} at {oc[1]:,.2f}; ERPNext {a.gl_account} shows "
                                          f"{float(gl):,.2f}. List the items not yet in both, or correct the posting.")

    def r9(self):
        known = set(self.f.get_all("Sungas Collection Account", pluck="name"))
        for e in self._events({"kind": ["in", OWN_KINDS]}, extra_days=0):
            for no in set(ACCT_NO.findall(e.description or "")):
                if no in known:
                    continue
                key = f"R9:{no}"
                self.exception(key, "Unknown account check: own account not in register", e.posting_date, collection_account=e.collection_account,
                               expected=0, actual=e.amount, difference=0, assign=None,
                               detail=f"Account {no} appears on an own-account transfer ({(e.description or '')[:120]}). "
                                      "Add it to Collection Accounts with its tier, or explain.")

    def tiers(self):
        """Fill blank tiers; a Monthly (legacy) account with lines in the last 31 days moves to Daily."""
        from sungas.recon_match import notify, role_users
        f = self.f
        for a in self._accounts():
            if not a.check_tier:
                f.db.set_value("Sungas Collection Account", a.name, "check_tier",
                               default_tier(a.account_type, a.status), update_modified=False)
            elif a.check_tier == "C Monthly" and f.db.exists("Sungas Bank Event", {
                    "collection_account": a.name, "posting_date": [">=", self.today - timedelta(days=31)]}):
                f.db.set_value("Sungas Collection Account", a.name, "check_tier", "A Daily", update_modified=False)
                doc = f.get_doc("Sungas Collection Account", a.name)
                notify(doc, role_users(["Treasury and Plant Cash Control", "LPG Head of Finance"]),
                       f"Legacy account {a.name} is active again: now checked daily")

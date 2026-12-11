"""Patch 0062 -- a cashier asks for a receipt to be cancelled (with a reason); finance approves or declines.

Cashiers no longer hold Cancel on POS Invoice. A receipt can be cancelled only while its shift is open
(before it is closed into the day's sales); after that it is a return, and the request expires.
"""
from __future__ import annotations

import frappe
from frappe import _
from frappe.utils import flt, get_url_to_form, now_datetime

CR = "Sungas Cancellation Request"
FINANCE = {"LPG Head of Finance", "Accounts Manager"}
FINANCE_STAFF = "Accounts User"  # finance staff, but Plant Managers also hold it and are excluded


def can_decide(user=None) -> bool:
    roles = set(frappe.get_roles(user))
    return bool(roles & (FINANCE | {"System Manager"})) or (FINANCE_STAFF in roles and "LPG Plant Manager" not in roles)


def _finance_users() -> list[str]:
    users = set(frappe.get_all("Has Role", filters={"role": ["in", list(FINANCE | {FINANCE_STAFF})], "parenttype": "User"},
                               pluck="parent"))
    return sorted(u for u in users if u not in ("Administrator", "lmd-bot@sungas.org")
                  and frappe.db.get_value("User", u, "enabled") and can_decide(u))


def _bell(users, subject, name, act=False):
    from sungas.utils.bell import approval

    if act:  # 0078: Finance must decide -> bell + e-mail + WhatsApp
        approval(users, subject, f"<p>{subject}</p>", CR, name, state="Pending")
        return
    for u in users:
        frappe.get_doc({"doctype": "Notification Log", "for_user": u, "type": "Alert", "subject": subject,
                        "document_type": CR, "document_name": name}).insert(ignore_permissions=True)


def _closed_into_sales(inv) -> bool:
    return bool(inv.get("consolidated_invoice")) or inv.status == "Consolidated"


@frappe.whitelist(methods=["POST"])
def request(invoice: str, reason: str) -> dict:
    reason = (reason or "").strip()
    if len(reason) < 5:
        frappe.throw(_("Write the reason for cancelling this receipt."))
    if not frappe.db.exists("POS Invoice", invoice):
        frappe.throw(_("Receipt {0} not found.").format(invoice))
    inv = frappe.get_doc("POS Invoice", invoice)
    if inv.docstatus != 1:
        frappe.throw(_("Only a completed (submitted) receipt can be cancelled."))
    if inv.is_return:
        frappe.throw(_("{0} is a return, not a sale.").format(invoice))
    if _closed_into_sales(inv):
        frappe.throw(_("{0} is already closed into the day's sales. Ask the Plant Manager to record a return.").format(invoice))
    if frappe.db.exists(CR, {"pos_invoice": invoice, "status": "Pending"}):
        frappe.throw(_("A cancellation request for {0} is already waiting for Finance.").format(invoice))
    doc = frappe.get_doc({"doctype": CR, "pos_invoice": invoice, "pos_profile": inv.pos_profile,
                          "customer": inv.customer_name or inv.customer, "amount": inv.grand_total,
                          "requested_by": frappe.session.user, "reason": reason, "status": "Pending"})
    doc.insert(ignore_permissions=True)
    _bell(_finance_users(), f"Cancel receipt {invoice} (NGN {flt(inv.grand_total):,.2f}) at {inv.pos_profile}? {reason[:80]}",
          doc.name, act=True)
    return {"name": doc.name, "message": _("Request {0} sent to Finance. The receipt stays valid until they approve.").format(doc.name)}


@frappe.whitelist(methods=["POST"])
def decide(name: str, approve: int = 1, note: str = "", reversal_reference: str = "") -> dict:
    if not can_decide():
        frappe.throw(_("Only Finance approves receipt cancellations."), frappe.PermissionError)
    doc = frappe.get_doc(CR, name)
    if doc.status != "Pending":
        frappe.throw(_("{0} is already {1}.").format(name, doc.status))
    if doc.requested_by == frappe.session.user:
        frappe.throw(_("You cannot decide on your own request."))
    approve = int(approve)
    if not approve and not (note or "").strip():
        frappe.throw(_("Write why the request is declined."))
    inv = frappe.get_doc("POS Invoice", doc.pos_invoice)
    status = "Declined"
    if approve:
        if _closed_into_sales(inv):
            status = "Expired"
            note = (note + " " if note else "") + "Receipt was already closed into the day's sales; record a return."
        elif inv.docstatus == 1:
            ref = (reversal_reference or doc.get("reversal_reference") or "").strip()
            if _non_cash(inv) and not ref:
                frappe.throw(_("This receipt was paid by POS terminal or transfer. Enter the terminal reversal or refund "
                               "reference before approving."))
            if ref:
                doc.db_set("reversal_reference", ref)
            inv.flags.ignore_permissions = True
            inv.add_comment("Info", f"Cancelled on request {name} ({doc.reason}) approved by {frappe.session.user}.")
            inv.cancel()
            status = "Approved"
    doc.db_set({"status": status, "decided_by": frappe.session.user, "decided_on": now_datetime(),
                "decision_note": (note or "").strip()})
    _bell([doc.requested_by], f"Cancellation of {doc.pos_invoice}: {status}. {(note or '')[:80]}", name)
    msg = {"Approved": _("{0} is cancelled."), "Declined": _("Request declined; {0} stays valid."),
           "Expired": _("{0} was already closed into the day's sales; record a return instead.")}[status]
    return {"status": status, "message": msg.format(doc.pos_invoice), "link": get_url_to_form(CR, name)}


# ---------------------------------------------------------------- Patch 0072 (Rev 8 U4)
def _non_cash(inv) -> bool:
    return any(flt(p.amount) and frappe.get_cached_value("Mode of Payment", p.mode_of_payment, "type") != "Cash"
               for p in inv.payments or [])


def _policy(field, default):
    return frappe.db.get_single_value("Sungas Close Policy", field) or default


def sweep_pending() -> dict:
    """Hourly, 07:00-21:00: a request pending past the response time -> deputy + Head of Finance (once)."""
    from frappe.utils import add_to_date

    now = now_datetime()
    if not 7 <= now.hour < 21:
        return {"escalated": 0}
    hours = flt(_policy("cancel_response_hours", 2))
    cutoff = add_to_date(now, hours=-hours)
    deputy = _policy("cancel_deputy", None)
    hof = set(frappe.get_all("Has Role", filters={"role": "LPG Head of Finance", "parenttype": "User"}, pluck="parent"))
    to = sorted(({deputy} if deputy else set()) | hof - {"Administrator"})
    n = 0
    for r in frappe.get_all(CR, filters={"status": "Pending", "escalated": 0, "creation": ["<", cutoff]},
                            fields=["name", "pos_invoice", "amount", "pos_profile"]):
        _bell(to, f"OVERDUE {hours:g} h: cancel receipt {r.pos_invoice} (NGN {flt(r.amount):,.2f}) at {r.pos_profile}?", r.name, act=True)
        frappe.db.set_value(CR, r.name, "escalated", 1, update_modified=False)
        n += 1
    frappe.db.commit()
    return {"escalated": n}


def closing_notice(doc, method=None):
    """POS Closing Shift validate: a pending request does not block the close, but it shows on it."""
    pending = frappe.get_all(CR, filters={"status": "Pending", "pos_profile": doc.pos_profile}, pluck="pos_invoice")
    if pending:
        frappe.msgprint(_("Cancellation requests still waiting for Finance: {0}. The close continues; if Finance approves "
                          "after the close, the receipt is returned instead.").format(", ".join(pending)),
                        title=_("Pending cancellation requests"), indicator="orange")


def weekly_report() -> dict:
    """Daily job; on the review day (Sungas Close Policy) send last week's cancellations by cashier to the Head of Finance."""
    from frappe.utils import add_days, getdate, nowdate

    today = getdate(nowdate())
    if today.strftime("%A") != _policy("weekly_review_day", "Monday"):
        return {"sent": 0}
    start, end = add_days(today, -7), add_days(today, -1)
    rows = frappe.db.sql(
        f"""select requested_by, status, count(*) n, sum(amount) amt from `tab{CR}`
            where date(creation) between %s and %s group by requested_by, status order by requested_by""",
        (start, end), as_dict=True)
    if not rows:
        return {"sent": 0}
    body = "".join(f"<tr><td>{frappe.utils.escape_html(r.requested_by)}</td><td>{r.status}</td>"
                   f"<td style='text-align:right'>{r.n}</td><td style='text-align:right'>{flt(r.amt):,.2f}</td></tr>" for r in rows)
    html = (f"<p>Receipt cancellation requests {start} to {end}, by cashier.</p><table border='1' cellspacing='0' "
            f"style='border-collapse:collapse'><tr><th>Cashier</th><th>Outcome</th><th>Count</th><th>NGN</th></tr>{body}</table>")
    to = sorted(set(frappe.get_all("Has Role", filters={"role": "LPG Head of Finance", "parenttype": "User"}, pluck="parent"))
                - {"Administrator"})
    if to:
        frappe.sendmail(recipients=[frappe.db.get_value("User", u, "email") or u for u in to],
                        subject=f"[SCL] Receipt cancellations by cashier, week to {end}", message=html, now=False)
    return {"sent": len(to)}

"""Patch 0073 -- Bank Deposit: the Plant Manager banks the cash handed over by tills, riders and field officers.

One deposit can cover any handovers not yet banked (several days). Up to Close Policy max_cash_held may be held back
at the plant with a reason; it is disclosed to Finance and carried into the next deposit. Posting: a draft bank entry
Dr bank / Cr Cash in Transit, submitted by Finance after matching the bank statement (as in 0043).
"""
from __future__ import annotations

import frappe
from frappe import _
from frappe.utils import add_days, escape_html, flt, getdate, nowdate

from sungas.shift_controls import (BANK_MATCH_DAYS, DECIDE_ALL, FINANCE, HEADS, LODGEMENT, TRANSIT_ACCOUNT, _je,
                                   _plant_manager, _ring, check_slip)

DEPOSIT = "Sungas Bank Deposit"


def _dring(*args, **kw):
    # 0078: deposit alerts link to the Bank Deposit (they pointed at a Cash Handover of the same name)
    return _ring(*args, doctype=DEPOSIT, **kw)


def _policy(field, default):
    v = frappe.db.get_single_value("Sungas Close Policy", field)
    return default if v in (None, "") else v


def _earlier_held(doc) -> list:
    return frappe.get_all(DEPOSIT, filters={"plant": doc.plant, "docstatus": 1, "held_back": [">", 0],
                                            "carried_to": ["in", ["", None]], "name": ["!=", doc.name or ""]},
                          fields=["name", "held_back"])


@frappe.whitelist()
def pending_handovers(plant: str) -> list:
    """Cash the Plant Manager has received and not yet banked."""
    return frappe.get_all(LODGEMENT, filters={"plant": plant, "docstatus": 1, "status": "With Plant Manager",
                                              "bank_deposit": ["in", ["", None]]},
                          fields=["name as handover", "shift_date", "cashier", "pos_profile", "lodged_amount as amount"],
                          order_by="shift_date")


def validate(doc):
    from sungas.lpg_fill import user_plants

    user = frappe.session.user
    if not set(frappe.get_roles()) & DECIDE_ALL and user != "Administrator" and doc.plant not in user_plants(user):
        frappe.throw(_("Only the Plant Manager of {0} or Finance can record this deposit.").format(doc.plant))
    doc.plant_manager = doc.plant_manager or _plant_manager(None, doc.plant)
    seen = set()
    for r in doc.handovers:
        h = frappe.db.get_value(LODGEMENT, r.handover, ["plant", "status", "docstatus", "bank_deposit", "shift_date",
                                                        "cashier", "pos_profile", "lodged_amount"], as_dict=True)
        if not h or h.docstatus != 1 or h.plant != doc.plant:
            frappe.throw(_("Row {0}: {1} is not a confirmed cash handover of {2}.").format(r.idx, r.handover, doc.plant))
        if r.handover in seen or (h.bank_deposit and h.bank_deposit != doc.name
                                  and frappe.db.get_value(DEPOSIT, h.bank_deposit, "docstatus") != 2):
            frappe.throw(_("Row {0}: {1} is already in another deposit.").format(r.idx, r.handover))
        if doc.docstatus == 0 and h.status != "With Plant Manager":
            frappe.throw(_("Row {0}: {1} is {2}, not cash held by the Plant Manager.").format(r.idx, r.handover, h.status))
        seen.add(r.handover)
        r.shift_date, r.cashier, r.pos_profile, r.amount = h.shift_date, h.cashier, h.pos_profile, flt(h.lodged_amount)
    doc.carried_in = sum(flt(x.held_back) for x in _earlier_held(doc))
    doc.total_held = flt(doc.carried_in + sum(flt(r.amount) for r in doc.handovers), 2)
    if flt(doc.amount_banked) <= 0:
        frappe.throw(_("Enter the amount banked."))
    if flt(doc.amount_banked) > doc.total_held + 0.5:
        frappe.throw(_("Amount banked {0:,.2f} is more than the cash held {1:,.2f}. Add the missing handovers.")
                     .format(flt(doc.amount_banked), doc.total_held))
    doc.held_back = max(flt(doc.total_held - flt(doc.amount_banked), 2), 0)
    limit = flt(_policy("max_cash_held", 50000))
    if doc.held_back > limit:
        frappe.throw(_("You may hold back at most {0:,.0f} at the plant (Sungas Close Policy). Bank at least {1:,.2f}.")
                     .format(limit, doc.total_held - limit), title=_("Too much cash held back"))
    if doc.held_back >= 1 and not (doc.held_back_reason or "").strip():
        frappe.throw(_("Say why {0:,.2f} is held back at the plant.").format(doc.held_back))
    if doc.lodged_via == "Cash deposit agent":
        missing = [lbl for f, lbl in (("deposit_agent_name", "agent name"), ("deposit_agent_phone", "agent phone"),
                                      ("deposit_agent_reference", "agent's deposit reference"))
                   if not (doc.get(f) or "").strip()]
        if missing:
            frappe.throw(_("Cash lodged through a deposit agent: enter the {0}.").format(", ".join(missing)))
    check_slip(doc)
    if doc.docstatus == 0:
        doc.status = "Draft"


def on_submit(doc):
    from sungas.lpg_fill import _ensure_account, role_users

    transit = _ensure_account(doc.company, TRANSIT_ACCOUNT, "Asset", ("Current Assets",))
    cc = frappe.db.get_value("POS Profile", doc.handovers[0].pos_profile, "cost_center") if doc.handovers else None
    amt = flt(doc.amount_banked, 2)
    plant = (doc.plant or "").replace(" - SCL", "")
    via = (f", agent {doc.deposit_agent_name} {doc.deposit_agent_phone} ref {doc.deposit_agent_reference}"
           if doc.lodged_via == "Cash deposit agent" else "")
    remark = (f"{doc.name}: {plant} cash banked ({len(doc.handovers)} handovers"
              f"{', with earlier held-back cash' if doc.carried_in else ''}), teller {doc.teller_no}{via}"
              " -- submit only after matching the bank statement")
    doc.lodgement_date = doc.deposit_date
    j = _je(doc, [{"account": doc.bank_account, "debit_in_account_currency": amt, "cost_center": cc},
                  {"account": transit, "credit_in_account_currency": amt, "cost_center": cc}], remark, submit=False)
    doc.db_set({"bank_journal": j, "status": "In Transit", "escalation": 0})
    for r in doc.handovers:
        frappe.db.set_value(LODGEMENT, r.handover, {"status": "In Deposit", "bank_deposit": doc.name})
    for x in _earlier_held(doc):
        frappe.db.set_value(DEPOSIT, x.name, "carried_to", doc.name, update_modified=False)
    _dring(role_users(FINANCE), _("Match bank deposit {0}: {1:,.0f} at {2}").format(doc.name, amt, plant),
          _("<p>{0} banked {1:,.2f} ({2}, teller {3}, {4}). Match it to the bank statement, then submit the draft bank "
            "posting <b>{5}</b>.</p>").format(escape_html(doc.plant_manager or ""), amt, escape_html(doc.bank_account),
                                              escape_html(doc.teller_no), doc.deposit_date, j), doc.name, act=True)
    if flt(doc.held_back) >= 1:
        _dring(role_users(FINANCE + HEADS), _("Cash held back at {0}: {1:,.0f}").format(plant, flt(doc.held_back)),
              _("<p>{0}: of {1:,.2f} cash held, {2:,.2f} was banked and {3:,.2f} is kept at the plant. Reason: {4}</p>")
              .format(doc.name, flt(doc.total_held), amt, flt(doc.held_back), escape_html(doc.held_back_reason or "")),
              doc.name)


def on_cancel(doc):
    if doc.bank_journal and frappe.db.get_value("Journal Entry", doc.bank_journal, "docstatus") == 1:
        frappe.throw(_("The bank posting {0} is already matched and submitted - cancel it first.").format(doc.bank_journal))
    if frappe.db.exists(DEPOSIT, {"name": doc.carried_to or "", "docstatus": 1}):
        frappe.throw(_("The cash held back here is in deposit {0} - cancel that first.").format(doc.carried_to))
    je = doc.bank_journal
    doc.db_set("bank_journal", None)  # 0079: clear the link first, or the draft journal cannot be deleted
    if je and frappe.db.exists("Journal Entry", je):
        frappe.delete_doc("Journal Entry", je, ignore_permissions=True)
    for r in doc.handovers:
        frappe.db.set_value(LODGEMENT, r.handover, {"status": "With Plant Manager", "bank_deposit": None})
    for n in frappe.get_all(DEPOSIT, filters={"carried_to": doc.name}, pluck="name"):
        frappe.db.set_value(DEPOSIT, n, "carried_to", None, update_modified=False)
    doc.db_set({"status": "Cancelled", "bank_journal": None})


def journal_submitted(je):
    name = frappe.db.get_value(DEPOSIT, {"bank_journal": je.name, "docstatus": 1})
    if name:
        frappe.db.set_value(DEPOSIT, name, {"status": "Banked", "banked_on": nowdate(), "banked_by": frappe.session.user})
        for h in frappe.get_all("Sungas Bank Deposit Handover", filters={"parent": name}, pluck="handover"):
            frappe.db.set_value(LODGEMENT, h, {"status": "Banked", "banked_on": nowdate(), "banked_by": frappe.session.user})


def journal_cancelled(je):
    name = frappe.db.get_value(DEPOSIT, {"bank_journal": je.name, "docstatus": 1})
    if name:
        frappe.db.set_value(DEPOSIT, name, {"status": "In Transit", "banked_on": None, "banked_by": None})
        for h in frappe.get_all("Sungas Bank Deposit Handover", filters={"parent": name}, pluck="handover"):
            frappe.db.set_value(LODGEMENT, h, {"status": "In Deposit", "banked_on": None, "banked_by": None})


@frappe.whitelist(methods=["POST"])
def reject_slip(name: str, reason: str) -> dict:
    """Rev 8 R7: the Treasury desk rejects an unclear slip; the Plant Manager attaches a clearer one."""
    from sungas.receipt_cancel import can_decide

    if not can_decide():
        frappe.throw(_("Only the Treasury and Plant Cash Control desk (Finance) can reject a slip."), frappe.PermissionError)
    if not (reason or "").strip():
        frappe.throw(_("Say what is wrong with the slip."))
    doc = frappe.get_doc(DEPOSIT, name)
    if doc.docstatus != 1 or doc.status != "In Transit":
        frappe.throw(_("Only a deposit In Transit (not yet matched) can have its slip rejected."))
    days = int(_policy("slip_resubmit_working_days", 1))
    due, d = getdate(nowdate()), 0
    while d < days:
        due = add_days(due, 1)
        d += due.weekday() < 5
    doc.db_set({"status": "Slip Rejected", "slip_rejected_reason": reason.strip(), "slip_resubmit_by": due, "escalation": 0})
    _dring([doc.plant_manager], _("Deposit slip rejected - {0}").format(doc.name),
          _("<p>Finance could not accept the slip for {0}: {1}. Attach a clearer photo by {2}.</p>")
          .format(doc.name, escape_html(reason.strip()), frappe.utils.formatdate(due)), doc.name, act=True)
    return {"status": "Slip Rejected", "due": str(due)}


@frappe.whitelist(methods=["POST"])
def resubmit_slip(name: str, deposit_slip: str) -> dict:
    from sungas.lpg_fill import role_users, user_plants

    doc = frappe.get_doc(DEPOSIT, name)
    if doc.status != "Slip Rejected":
        frappe.throw(_("This slip was not rejected."))
    if frappe.session.user != doc.plant_manager and doc.plant not in user_plants(frappe.session.user):
        frappe.throw(_("Only the Plant Manager of {0} can attach the new slip.").format(doc.plant))
    doc.deposit_slip = deposit_slip
    check_slip(doc)
    doc.db_set({"deposit_slip": deposit_slip, "status": "In Transit", "slip_resubmit_by": None})
    _dring(role_users(FINANCE), _("New deposit slip - {0}").format(doc.name),
          _("<p>{0} attached a new slip for {1}. Previous reason: {2}</p>").format(
              escape_html(frappe.session.user), doc.name, escape_html(doc.slip_rejected_reason or "")), doc.name, act=True)
    return {"status": "In Transit"}


def sweep(today) -> dict:
    from sungas.lpg_fill import role_users

    out = {"finance": 0, "escalated": 0}
    for r in frappe.get_all(DEPOSIT, filters={"docstatus": 1, "status": "In Transit", "escalation": ["<", 3],
                                              "deposit_date": ["<=", add_days(today, -BANK_MATCH_DAYS)]},
                            fields=["name", "plant", "bank_journal", "amount_banked", "deposit_date"]):
        _dring(role_users(FINANCE + ("Internal Control",)),
              _("Bank deposit not matched in {0} days - {1}").format(BANK_MATCH_DAYS, r.name),
              _("<p>{0} ({1}, {2:,.2f}, banked {3}) is still not matched. Check the bank statement and submit {4}, "
                "or raise it with the Plant Manager.</p>").format(r.name, escape_html(r.plant or ""), flt(r.amount_banked),
                                                                   r.deposit_date, r.bank_journal), r.name)
        frappe.db.set_value(DEPOSIT, r.name, "escalation", 3, update_modified=False)
        out["finance"] += 1
    for r in frappe.get_all(DEPOSIT, filters={"docstatus": 1, "status": "Slip Rejected", "escalation": 0,
                                              "slip_resubmit_by": ["<", today]},
                            fields=["name", "plant", "plant_manager", "slip_resubmit_by"]):
        _dring(role_users(HEADS) + [r.plant_manager], _("New deposit slip overdue - {0}").format(r.name),
              _("<p>{0} ({1}): the clearer slip was due by {2}.</p>").format(r.name, escape_html(r.plant or ""),
                                                                           r.slip_resubmit_by), r.name, act=True)
        frappe.db.set_value(DEPOSIT, r.name, "escalation", 1, update_modified=False)
        out["escalated"] += 1
    return out

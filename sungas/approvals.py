"""Patch 0078 -- 'Waiting for my approval': everything the signed-in user must act on, with how long it has waited."""
from __future__ import annotations

import frappe
from frappe.utils import get_datetime, now_datetime

REPORT = "Waiting for My Approval"


def _row(what, doctype, name, status, since, detail=""):
    hours = round((now_datetime() - get_datetime(since)).total_seconds() / 3600, 1) if since else None
    return {"what": what, "doctype": doctype, "name": name, "status": status, "since": since,
            "hours": hours, "detail": detail}


def _workflow(user):
    from frappe.model.workflow import get_workflow_name

    roles = set(frappe.get_roles(user))
    out = []
    for wa in frappe.get_all("Workflow Action", filters={"status": "Open"},
                             fields=["name", "reference_doctype", "reference_name", "workflow_state", "creation"]):
        allowed = set(frappe.get_all("Workflow Action Permitted Role", filters={"parent": wa.name}, pluck="role"))
        if not allowed & roles or not frappe.db.exists(wa.reference_doctype, wa.reference_name):
            continue
        wf = get_workflow_name(wa.reference_doctype)
        state_field = frappe.db.get_value("Workflow", wf, "workflow_state_field") or "workflow_state"
        if frappe.db.get_value(wa.reference_doctype, wa.reference_name, state_field) != wa.workflow_state:
            continue
        if not frappe.has_permission(wa.reference_doctype, "write", wa.reference_name, user):
            continue
        # by role, not by session user, so the 07:00 briefing can work out who holds each item
        actions = sorted(set(frappe.get_all("Workflow Transition", filters={
            "parent": wf, "state": wa.workflow_state, "allowed": ["in", list(roles)]}, pluck="action")))
        if actions:
            out.append(_row(wa.reference_doctype, wa.reference_doctype, wa.reference_name, wa.workflow_state,
                            wa.creation, " / ".join(actions)))
    return out


def _variance_cases(user):
    from sungas.variance_case import DT, W_CASHIER, W_HOF, W_HOO, W_PM, actors

    out = []
    for n in frappe.get_all(DT, filters={"docstatus": 0, "case_status": ["in", [W_CASHIER, W_PM, W_HOO, W_HOF]]},
                            pluck="name"):
        case = frappe.get_doc(DT, n)
        if user in actors(case):
            out.append(_row("Variance case", DT, n, case.case_status, case.get("waiting_since") or case.creation,
                            case.get("pos_profile") or ""))
    return out


def _stock_cases(user):
    from sungas.stock_check import SC, W_HOO, W_PM, _people

    out = []
    for n in frappe.get_all(SC, filters={"case_status": ["in", [W_PM, W_HOO]]}, pluck="name"):
        doc = frappe.get_doc(SC, n)
        if user in _people(doc, doc.case_status):
            out.append(_row("Stock check case", SC, n, doc.case_status, doc.get("waiting_since") or doc.creation,
                            (doc.plant or "").replace(" - SCL", "")))
    return out


def _cash(user, roles):
    from sungas.shift_controls import FINANCE, LODGEMENT

    out = [_row("Confirm cash handover", LODGEMENT, r.name, r.status, r.creation, f"{r.cash_to_lodge or 0:,.0f}")
           for r in frappe.get_all(LODGEMENT, filters={"docstatus": 0, "status": "Awaiting Handover", "plant_manager": user},
                                   fields=["name", "status", "creation", "cash_to_lodge"])]
    out += [_row("Bank this cash", LODGEMENT, r.name, r.status, r.modified, f"{r.lodged_amount or 0:,.0f}")
            for r in frappe.get_all(LODGEMENT, filters={"docstatus": 1, "status": "With Plant Manager", "plant_manager": user},
                                    fields=["name", "status", "modified", "lodged_amount"])]
    dep = "Sungas Bank Deposit"
    out += [_row("Attach a clearer deposit slip", dep, r.name, r.status, r.modified, r.plant or "")
            for r in frappe.get_all(dep, filters={"status": "Slip Rejected", "plant_manager": user},
                                    fields=["name", "status", "modified", "plant"])]
    if roles & set(FINANCE):
        out += [_row("Match bank deposit", dep, r.name, r.status, r.deposit_date, f"{r.amount_banked or 0:,.0f} {r.plant or ''}")
                for r in frappe.get_all(dep, filters={"docstatus": 1, "status": "In Transit"},
                                        fields=["name", "status", "deposit_date", "amount_banked", "plant"])]
    return out


def _cancellations(user):
    from sungas.receipt_cancel import CR, can_decide

    if not can_decide(user):
        return []
    return [_row("Receipt cancellation", CR, r.name, "Pending", r.creation, r.pos_invoice)
            for r in frappe.get_all(CR, filters={"status": "Pending"}, fields=["name", "creation", "pos_invoice"])]


def _group_requests(user):
    from sungas.commercial_desk import desk_users

    if user not in desk_users():
        return []
    dt = "Customer Group Change Request"
    return [_row("Customer group change", dt, r.name, "Pending", r.creation, r.get("customer") or "")
            for r in frappe.get_all(dt, filters={"status": "Pending"}, fields=["name", "creation", "customer"])]


def _recon_cases(user, roles):
    from sungas.sungas.doctype.sungas_reconciliation_case.sungas_reconciliation_case import FINANCE

    dt = "Sungas Reconciliation Case"
    out = [_row("Reconciliation case", dt, r.name, r.status, r.creation, f"{r.rule} {r.plant or ''}".strip())
           for r in frappe.get_all(dt, filters={"status": ["in", ["Open", "Investigating"]], "assigned_to": user},
                                   fields=["name", "status", "creation", "rule", "plant"])]
    if roles & FINANCE:
        out += [_row("Approve reconciliation case", dt, r.name, r.status, r.modified, r.resolution or "")
                for r in frappe.get_all(dt, filters={"status": "Awaiting approval", "resolved_by": ["!=", user]},
                                        fields=["name", "status", "modified", "resolution"])]
    return out


def items_for(user=None) -> list[dict]:
    user = user or frappe.session.user
    roles = set(frappe.get_roles(user))
    out = []
    for fn in (_workflow, _variance_cases, _stock_cases, _cancellations, _group_requests):
        try:
            out += fn(user)
        except Exception:
            frappe.log_error(frappe.get_traceback(), f"sungas.approvals.{fn.__name__}")
    try:
        out += _cash(user, roles)
    except Exception:
        frappe.log_error(frappe.get_traceback(), "sungas.approvals._cash")
    try:
        out += _recon_cases(user, roles)
    except Exception:
        frappe.log_error(frappe.get_traceback(), "sungas.approvals._recon_cases")
    return sorted(out, key=lambda r: -(r["hours"] or 0))


HEAD_ROLES = ("LPG Head of Operations", "LPG Head of Finance", "LPG Head of Sales", "LPG Head of HR", "COO")
OVERDUE_HOURS = 24


def overdue_map(users) -> dict:
    """{(doctype, name): row + 'holders'} for items waiting over 24 h, across the given users."""
    out = {}
    for u in users:
        for r in items_for(u):
            if (r["hours"] or 0) < OVERDUE_HOURS:
                continue
            out.setdefault((r["doctype"], r["name"]), {**r, "holders": []})["holders"].append(u)
    return out


@frappe.whitelist()
def count(filters=None) -> dict:
    return {"value": len(items_for()), "fieldtype": "Int", "route": ["query-report", REPORT]}

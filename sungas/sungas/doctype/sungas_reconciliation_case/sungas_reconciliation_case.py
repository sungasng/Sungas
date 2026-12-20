# Copyright (c) 2026, Manqala and contributors
import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import now_datetime

DESK = "Treasury and Plant Cash Control"
FINANCE = {DESK, "LPG Head of Finance", "Accounts Manager", "System Manager"}
CLOSED = ("Cleared", "Written off")


class SungasReconciliationCase(Document):
    def validate(self):
        before = self.get_doc_before_save()
        if before and self.status in CLOSED and before.status not in CLOSED and not self.flags.recon_ok:
            frappe.throw(_("Use Approve: a case is closed only by a second Finance person."))


def _case(name):
    doc = frappe.get_doc("Sungas Reconciliation Case", name)
    if doc.status in CLOSED:
        frappe.throw(_("This case is already closed."))
    return doc


@frappe.whitelist(methods=["POST"])
def take(name: str):
    doc = _case(name)
    doc.check_permission("write")
    doc.status, doc.assigned_to = "Investigating", frappe.session.user
    doc.save()


@frappe.whitelist(methods=["POST"])
def propose(name: str, resolution: str, note: str):
    doc = _case(name)
    doc.check_permission("write")
    if len((note or "").strip()) < 10:
        frappe.throw(_("Explain what was found (at least a sentence)."))
    doc.resolution, doc.resolution_note = resolution, note.strip()
    doc.status, doc.resolved_by = "Awaiting approval", frappe.session.user
    doc.save()
    from sungas.recon_match import notify_approvers
    notify_approvers(doc)


@frappe.whitelist(methods=["POST"])
def approve(name: str):
    doc = _case(name)
    if doc.status != "Awaiting approval":
        frappe.throw(_("The case must first be put up for approval with an explanation."))
    if not set(frappe.get_roles()) & FINANCE:
        frappe.throw(_("Only Finance can approve."), frappe.PermissionError)
    if frappe.session.user == doc.resolved_by:
        frappe.throw(_("A different Finance person must approve what you put up."), frappe.PermissionError)
    doc.status = "Written off" if doc.resolution == "Write off" else "Cleared"
    doc.approved_by, doc.approved_on = frappe.session.user, now_datetime()
    doc.flags.recon_ok = True
    doc.save(ignore_permissions=True)


@frappe.whitelist(methods=["POST"])
def send_back(name: str, reason: str):
    doc = _case(name)
    if not set(frappe.get_roles()) & FINANCE or frappe.session.user == doc.resolved_by:
        frappe.throw(_("Only a different Finance person can send it back."), frappe.PermissionError)
    doc.status = "Investigating"
    doc.add_comment("Comment", _("Sent back: {0}").format(reason))
    doc.save(ignore_permissions=True)

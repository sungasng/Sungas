# Copyright (c) 2026, Manqala and contributors
import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import now_datetime, nowdate

DESK = "Treasury and Plant Cash Control"
HOF = "LPG Head of Finance"
KEY_FIELDS = ("account_number", "bank", "account_name")


def _can_confirm(user=None) -> bool:
    return bool(set(frappe.get_roles(user)) & {DESK, HOF, "System Manager"})


class SungasCollectionAccount(Document):
    def validate(self):
        self.account_number = (self.account_number or "").strip()
        if not (self.account_number.isdigit() and len(self.account_number) == 10):
            frappe.throw(_("Account number must be 10 digits (NUBAN)."))
        plants = [r.plant for r in self.plants or []]
        if len(set(plants)) != len(plants):
            frappe.throw(_("A plant is listed twice."))
        n = len(plants)
        rule = {"Plant": n == 1, "Multi-plant": n >= 2, "Non-plant": n == 0, "Central sweep": True}
        if not rule.get(self.account_type, True):
            frappe.throw(_("{0} account: Plant = exactly one plant, Multi-plant = two or more, Non-plant = none.")
                         .format(self.account_type))
        before = self.get_doc_before_save()
        if before and self.confirmed and any(before.get(f) != self.get(f) for f in KEY_FIELDS):
            self.confirmed, self.confirmed_by, self.confirmed_on = 0, None, None
        if self.status == "Retired" and (not before or before.status != "Retired"):
            if not set(frappe.get_roles()) & {HOF, "System Manager"}:
                frappe.throw(_("Only the Head of Finance can retire an account."), frappe.PermissionError)
            if len((self.retire_check_note or "").strip()) < 10:
                frappe.throw(_("Record what the last 90 days of credits showed before retiring the account."))
            self.retired_by, self.retired_on = frappe.session.user, nowdate()


@frappe.whitelist(methods=["POST"])
def confirm(name: str) -> dict:
    """Treasury confirms bank, number and name; matching (Stage 3) uses confirmed accounts only."""
    if not _can_confirm():
        frappe.throw(_("Only the Treasury and Plant Cash Control desk or the Head of Finance can confirm an account."),
                     frappe.PermissionError)
    doc = frappe.get_doc("Sungas Collection Account", name)
    doc.confirmed, doc.confirmed_by, doc.confirmed_on = 1, frappe.session.user, now_datetime()
    doc.save()
    return {"name": doc.name, "confirmed": 1}

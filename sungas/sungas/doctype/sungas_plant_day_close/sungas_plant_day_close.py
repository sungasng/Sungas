"""Patch 0087 -- Plant Manager confirms a plant's day (one per plant per day, cannot be changed after saving)."""
import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import getdate, now_datetime, today

OVERRIDE = {"System Manager", "Treasury and Plant Cash Control", "LPG Head of Finance"}


class SungasPlantDayClose(Document):
    def validate(self):
        if not self.is_new():
            frappe.throw(_("A day close cannot be changed. Add a comment instead."))
        if getdate(self.close_date) >= getdate(today()):
            frappe.throw(_("You can only close a day that has ended."))
        user = frappe.session.user
        from sungas.lpg_fill import plant_managers

        if user not in plant_managers(self.plant) and not set(frappe.get_roles()) & OVERRIDE:
            frappe.throw(_("Only the plant's Plant Manager can close {0}.").format(self.plant), frappe.PermissionError)
        if not self.confirm:
            frappe.throw(_("Tick the confirmation box."))
        from sungas.recon_close import snapshot

        self.update(snapshot(self.plant, user))
        if self.overdue_with_me and len((self.note or "").strip()) < 10:
            frappe.throw(_("You have {0} overdue reconciliation case(s). Say in the note what is holding them up.")
                         .format(self.overdue_with_me))
        self.plant_manager, self.confirmed_on = user, now_datetime()

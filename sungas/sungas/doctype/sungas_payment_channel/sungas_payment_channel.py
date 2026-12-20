# Copyright (c) 2026, Manqala and contributors
import frappe
from frappe import _
from frappe.model.document import Document


class SungasPaymentChannel(Document):
    def validate(self):
        self.terminal_id = (self.terminal_id or "").strip().upper() or None
        self.virtual_account = (self.virtual_account or "").strip() or None
        if self.channel_type == "Virtual account":
            self.terminal_id = None
            if not self.virtual_account:
                frappe.throw(_("Enter the virtual account number."))
        else:
            self.virtual_account = None
            if not self.terminal_id and self.status == "Active":
                frappe.msgprint(_("Terminal ID is missing; card sales on this terminal cannot be matched until it is entered."),
                                indicator="orange", alert=True)
        if self.status == "Active" and not self.plant:
            frappe.throw(_("An active channel needs a plant."))
        if self.pos_profile and self.plant:
            wh = frappe.db.get_value("POS Profile", self.pos_profile, "warehouse")
            if wh and wh != self.plant:
                frappe.msgprint(_("Till {0} uses warehouse {1}, not {2}. Check the plant.").format(self.pos_profile, wh, self.plant),
                                indicator="orange", alert=True)

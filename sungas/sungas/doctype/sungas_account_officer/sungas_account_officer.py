# Copyright (c) 2026, Manqala and contributors
import frappe
from frappe import _
from frappe.model.document import Document


class SungasAccountOfficer(Document):
    def validate(self):
        for f, label in (("account_officer", "account officer"), ("cover_officer", "covering officer")):
            emp = self.get(f)
            if emp and not frappe.db.get_value("Employee", emp, "cell_number"):
                frappe.throw(_("The {0} has no phone on the Employee record. HR adds it first (D-S46); until then "
                               "leave it blank and the desk role takes the plant's cases.").format(label))

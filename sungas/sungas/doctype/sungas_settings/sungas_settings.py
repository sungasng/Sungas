# Copyright (c) 2022, Manqala and contributors
# For license information, please see license.txt

import frappe
from frappe.model.document import Document


class SungasSettings(Document):

    def on_save(self):
        frappe.clear_document_cache(self.doctype)

    def on_update(self):
        # Patch 0080: the toggle drives ERPNext's own payslip e-mail setting.
        frappe.db.set_single_value("Payroll Settings", "email_salary_slip_to_employee",
                                   1 if self.get("email_payslips_to_staff") else 0)

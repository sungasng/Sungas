"""Patch 0080: payslips are not e-mailed to staff for now. Switch: Sungas Settings > Payroll > Email payslips to staff."""
import frappe


def execute():
    frappe.reload_doc("sungas", "doctype", "sungas_settings")
    frappe.db.set_single_value("Sungas Settings", "email_payslips_to_staff", 0)
    frappe.db.set_single_value("Payroll Settings", "email_salary_slip_to_employee", 0)

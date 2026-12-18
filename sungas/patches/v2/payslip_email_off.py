"""Patch 0080: payslips are not e-mailed to staff for now. Turn on later: Payroll Settings > Email Salary Slip to Employee."""
import frappe


def execute():
    frappe.db.set_single_value("Payroll Settings", "email_salary_slip_to_employee", 0)

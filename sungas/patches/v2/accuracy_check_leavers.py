"""Patch 0100: the accuracy check warned 'Active with a salary structure but no slip' for staff whose relieving date
is before the payroll period (left, but never set to Left). They are rightly off the payroll; show them as a note."""
import frappe

NAME = "Sungas Payroll Accuracy Check"
OLD_FIELDS = '''fields=["name", "employee_name", "status", "rent_paid_annually", "custom_pension_exempt_reason", "designation"],'''
NEW_FIELDS = '''fields=["name", "employee_name", "status", "rent_paid_annually", "custom_pension_exempt_reason", "designation",
                                "relieving_date"],'''
OLD_RULE = '''    if e.status == "Active" and eid in ssa and eid not in counts:
        add("warning", eid, e.employee_name, "Active with a salary structure but no slip in this payroll")'''
NEW_RULE = '''    if e.status == "Active" and eid in ssa and eid not in counts:
        if e.relieving_date and str(e.relieving_date) < str(pe.start_date):
            add("info", eid, e.employee_name, "Left on " + str(e.relieving_date) + " but still marked Active: set status to Left")
        else:
            add("warning", eid, e.employee_name, "Active with a salary structure but no slip in this payroll")'''


def fix(script: str) -> str:
    if NEW_RULE in script:
        return script
    return script.replace(OLD_FIELDS, NEW_FIELDS).replace(OLD_RULE, NEW_RULE)


def execute():
    if not frappe.db.exists("Server Script", NAME):
        return
    script = frappe.db.get_value("Server Script", NAME, "script")
    new = fix(script)
    if new != script:
        frappe.db.set_value("Server Script", NAME, "script", new)

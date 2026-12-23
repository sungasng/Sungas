"""Patch 0103: staff paid in cash (Employee > Salary Mode = Cash) have no bank account; the accuracy check stops
calling that an error and lists them as a note instead."""
import frappe

NAME = "Sungas Payroll Accuracy Check"
OLD_FIELDS = '"custom_pension_exempt_reason", "designation"'
NEW_FIELDS = '"custom_pension_exempt_reason", "designation", "salary_mode"'
OLD_RULE = '''    if not (acct.isdigit() and len(acct) == 10) or not s.bank_name:
        add("error", s.employee, n, "Bank name or 10-digit account number missing on the slip")'''
NEW_RULE = '''    if e.get("salary_mode") == "Cash":
        add("info", s.employee, n, "Paid in cash (Salary Mode = Cash): on the cash pay list, not the bank upload")
    elif not (acct.isdigit() and len(acct) == 10) or not s.bank_name:
        add("error", s.employee, n, "Bank name or 10-digit account number missing on the slip")'''


def fix(script: str) -> str:
    if NEW_RULE in script:
        return script
    return script.replace(OLD_FIELDS, NEW_FIELDS, 1).replace(OLD_RULE, NEW_RULE)


def execute():
    if not frappe.db.exists("Server Script", NAME):
        return
    script = frappe.db.get_value("Server Script", NAME, "script")
    new = fix(script)
    if new != script:
        frappe.db.set_value("Server Script", NAME, "script", new)

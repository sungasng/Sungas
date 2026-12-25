"""Patch 0110a: the payroll accuracy check recomputes PAYE with the same rent-relief rule as the salary structure
(0110): N500,000 presumed unless rent evidence is recorded, then 20% of declared rent, capped at N500,000."""
import frappe

NAME = "Sungas Payroll Accuracy Check"
OLD_DEF = "def paye_monthly(gross, pension, rent, bands=BANDS):\n    relief = 0.20 * rent if rent < 2500000 else 500000\n"
NEW_DEF = ("def paye_monthly(gross, pension, rent, bands=BANDS, evidence=0):\n"
           "    relief = (0.20 * rent if rent < 2500000 else 500000) if evidence else 500000\n")
OLD_FIELDS = '"rent_paid_annually", "custom_pension_exempt_reason"'
NEW_FIELDS = '"rent_paid_annually", "custom_rent_evidence_received", "custom_pension_exempt_reason"'
OLD_CALL = 'float(e.get("rent_paid_annually") or 0))'
NEW_CALL = 'float(e.get("rent_paid_annually") or 0), evidence=e.get("custom_rent_evidence_received"))'


def fix(script: str) -> str:
    if NEW_DEF in script:
        return script
    return script.replace(OLD_DEF, NEW_DEF, 1).replace(OLD_FIELDS, NEW_FIELDS, 1).replace(OLD_CALL, NEW_CALL, 1)


def execute():
    if not frappe.db.exists("Server Script", NAME):
        return
    script = frappe.db.get_value("Server Script", NAME, "script")
    new = fix(script)
    if new != script:
        frappe.db.set_value("Server Script", NAME, "script", new)

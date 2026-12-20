"""Patch 0083 (reconciliation Stage 2): statement import, Bank Event log, Provider Transaction log, R1 report;
adds GT 0001830144 (Squad payouts and customer transfers), which was not in Treasury's register."""
import frappe


def execute():
    for dt in ("sungas_statement_import", "sungas_bank_event", "sungas_provider_transaction"):
        frappe.reload_doc("sungas", "doctype", dt)
    frappe.reload_doc("sungas", "report", "card_sales_vs_provider")
    if not frappe.db.exists("Sungas Collection Account", "0001830144"):
        d = frappe.get_doc({"doctype": "Sungas Collection Account", "account_number": "0001830144", "bank": "GT Bank",
                            "account_name": "SQUAD SUNGAS COMPANY LIMITED", "account_type": "Central sweep",
                            "provider": "Squad" if frappe.db.exists("Sungas Payment Provider", "Squad") else None,
                            "status": "Active", "confirmed": 0,
                            "check_note": "Not in Treasury's register. Statements show Squad auto-payouts (merchant "
                                          "2058ED021182202 and codes NHVL7ECV, 85T3TNHY, GTPOABX5YS, VBDZEW4M), customer "
                                          "transfers and daily sweeps from Pedro, Ikeja and Eleme GT accounts."})
        d.flags.ignore_permissions = True
        d.insert()

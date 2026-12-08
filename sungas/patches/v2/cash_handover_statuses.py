"""Patch 0073: cash lodgements waiting for the Plant Manager are now cash handovers."""
import frappe


def execute():
    frappe.db.sql("""update `tabSungas Cash Lodgement` set status = 'Awaiting Handover'
                     where docstatus = 0 and status = 'Awaiting Lodgement'""")

"""Patch 0084 -- whitelisted entry points for reconciliation (Run matching now, Unknown Codes -> register)."""
import frappe
from frappe import _
from frappe.utils import date_diff


@frappe.whitelist(methods=["POST"])
def run_now(from_date: str, to_date: str) -> dict:
    if date_diff(to_date, from_date) > 31 or date_diff(to_date, from_date) < 0:
        frappe.throw(_("Choose a range of up to 31 days."))
    from sungas.recon_match import run_now as go
    return go(from_date, to_date)


@frappe.whitelist(methods=["POST"])
def add_to_register(code: str, kind: str, plant: str, provider: str = None, pos_profile: str = None) -> str:
    from sungas.recon_match import add_to_register as add
    return add(code.strip().upper() if kind != "Virtual account" else code.strip(), kind, plant, provider, pos_profile)

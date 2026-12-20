"""Patch 0085 -- transfers into legacy or shared (multi-plant) accounts, by payer, so Customer Service can ask frequent
payers to use their plant's own virtual account."""
from frappe import _
from frappe.utils import add_days, today

from sungas.recon_pack import legacy_rows


def execute(filters=None):
    f = filters or {}
    cols = [
        {"fieldname": "payer", "label": _("Payer"), "fieldtype": "Data", "width": 220},
        {"fieldname": "account", "label": _("Account"), "fieldtype": "Link", "options": "Sungas Collection Account", "width": 120},
        {"fieldname": "bank", "label": _("Bank"), "fieldtype": "Data", "width": 90},
        {"fieldname": "status", "label": _("Status"), "fieldtype": "Data", "width": 80},
        {"fieldname": "plants", "label": _("Plants on the account"), "fieldtype": "Data", "width": 180},
        {"fieldname": "transfers", "label": _("Transfers"), "fieldtype": "Int", "width": 85},
        {"fieldname": "amount", "label": _("Amount"), "fieldtype": "Currency", "width": 130},
        {"fieldname": "first", "label": _("First"), "fieldtype": "Date", "width": 95},
        {"fieldname": "last", "label": _("Last"), "fieldtype": "Date", "width": 95},
    ]
    return cols, legacy_rows(f.get("from_date") or add_days(today(), -7), f.get("to_date") or add_days(today(), -1))

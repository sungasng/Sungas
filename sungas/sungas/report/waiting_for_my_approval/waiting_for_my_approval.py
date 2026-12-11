"""Patch 0078 -- everything waiting for the signed-in user."""
from frappe import _

from sungas.approvals import items_for


def execute(filters=None):
    columns = [
        {"fieldname": "what", "label": _("What"), "fieldtype": "Data", "width": 200},
        {"fieldname": "doctype", "label": _("Type"), "fieldtype": "Link", "options": "DocType", "hidden": 1},
        {"fieldname": "name", "label": _("Document"), "fieldtype": "Dynamic Link", "options": "doctype", "width": 190},
        {"fieldname": "status", "label": _("Status"), "fieldtype": "Data", "width": 190},
        {"fieldname": "detail", "label": _("Detail / you can"), "fieldtype": "Data", "width": 220},
        {"fieldname": "since", "label": _("Waiting since"), "fieldtype": "Datetime", "width": 160},
        {"fieldname": "hours", "label": _("Hours waiting"), "fieldtype": "Float", "precision": 1, "width": 110},
    ]
    return columns, items_for()

"""Patch 0085a: the Treasury officer's Employee name is Omodolapo Deborah Adebayo, so 0082 did not link her.
Link her to the plants the register gives "Dolapo Adebayo", as covering officer where the officer is not yet set up,
and give her the Treasury and Plant Cash Control role."""
import json
from pathlib import Path

import frappe

DESK = "Treasury and Plant Cash Control"
SEED = Path(__file__).with_name("recon_register_seed.json")


def _dolapo():
    for pat in ("%omodolapo%adebayo%", "%omodolapo%abebayo%", "%omodolapo%", "%dolapo%adebayo%"):
        rows = frappe.get_all("Employee", filters={"employee_name": ["like", pat], "status": "Active"},
                              fields=["name", "user_id", "cell_number", "employee_name"])
        if len(rows) == 1:
            return rows[0]
    return None


def execute():
    e = _dolapo()
    if not e:
        print("0085a: no single active Employee found for Omodolapo Deborah Adebayo; link her by hand")
        return
    plants = [p for p, o in json.loads(SEED.read_text())["officers"].items() if o == "Dolapo Adebayo"]
    for name in frappe.get_all("Sungas Account Officer", fields=["name", "account_officer", "cover_officer"]):
        mine = name.name in plants
        if e.cell_number:
            if mine and not name.account_officer:
                frappe.db.set_value("Sungas Account Officer", name.name, {"account_officer": e.name, "note": None})
            elif not mine and not name.account_officer and not name.cover_officer:
                frappe.db.set_value("Sungas Account Officer", name.name, "cover_officer", e.name)
        elif mine:
            frappe.db.set_value("Sungas Account Officer", name.name, "note",
                                f"{e.employee_name}: no phone on the Employee record. HR adds it (D-S46), then pick her here.")
    if e.user_id and not frappe.db.exists("Has Role", {"parent": e.user_id, "role": DESK}):
        u = frappe.get_doc("User", e.user_id)
        u.flags.ignore_permissions = True
        u.add_roles(DESK)

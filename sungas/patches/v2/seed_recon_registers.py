"""Patch 0082 (reconciliation Stage 1): desk role, providers, collection accounts, payment channels and account
officers from Treasury's 'Plant Payment Channels' register. Every account is loaded unconfirmed."""
import json
from pathlib import Path

import frappe

DESK = "Treasury and Plant Cash Control"
PROVIDERS = [("Stanbic", "Bank"), ("GT Bank", "Aggregator"), ("Wema", "Bank"), ("Zenith", "Bank"),
             ("Moniepoint", "Aggregator"), ("Keystone", "Bank"), ("First Bank", "Bank"), ("Fidelity Bank", "Bank"),
             ("OPay", "Aggregator"), ("ALAT", "Gateway"), ("Squad", "Gateway")]
OFFICERS = {"Dolapo Adebayo": ["Omodolapo Deborah Adebayo", "Dolapo Adebayo"], "Esther Agidi": ["Esther Alao", "Esther Agidi"],
            "Victoria Atiyoe": ["Esenam Atiyoe Victoria", "Victoria Atiyoe"]}
SEED = Path(__file__).with_name("recon_register_seed.json")


def _employee(names):
    for n in names:
        e = frappe.db.get_value("Employee", {"employee_name": n, "status": "Active"}, ["name", "user_id", "cell_number"],
                                as_dict=True)
        if e:
            return e
    first, last = names[0].split()[0], names[0].split()[-1]
    return frappe.db.get_value("Employee", {"employee_name": ["like", f"%{first}%{last}%"], "status": "Active"},
                               ["name", "user_id", "cell_number"], as_dict=True)


def _ins(doc):
    d = frappe.get_doc(doc)
    d.flags.ignore_permissions = True
    d.insert()
    return d


def execute():
    for dt in ("sungas_payment_provider", "sungas_collection_account_plant", "sungas_collection_account",
               "sungas_payment_channel", "sungas_account_officer"):
        frappe.reload_doc("sungas", "doctype", dt)
    if not frappe.db.exists("Role", DESK):
        _ins({"doctype": "Role", "role_name": DESK, "desk_access": 1})
    data = json.loads(SEED.read_text())
    plants = set(frappe.get_all("Warehouse", pluck="name"))
    for name, kind in PROVIDERS:
        if not frappe.db.exists("Sungas Payment Provider", name):
            _ins({"doctype": "Sungas Payment Provider", "provider_name": name, "provider_kind": kind,
                  "notes": "Charge rate, settlement day and report time to be supplied by Treasury."})
    for a in data["accounts"]:
        if frappe.db.exists("Sungas Collection Account", a["account_number"]):
            continue
        rows = [{"plant": p} for p in a["plants"] if p in plants]
        kind = a["account_type"]
        if kind == "Plant" and len(rows) != 1:
            kind = "Non-plant" if not rows else kind
        _ins({"doctype": "Sungas Collection Account", **{k: a[k] for k in ("account_number", "bank", "account_name")},
              "provider": a["bank"] if frappe.db.exists("Sungas Payment Provider", a["bank"]) else None,
              "account_type": kind, "status": a["status"], "plants": rows, "confirmed": 0,
              "check_note": a.get("check_note")})
    for c in data["channels"]:
        key = {"terminal_id": c["terminal_id"]} if c.get("terminal_id") else (
            {"virtual_account": c["virtual_account"]} if c.get("virtual_account") else {"register_row": c["register_row"]})
        if frappe.db.exists("Sungas Payment Channel", key):
            continue
        acc = c.get("collection_account")
        _ins({"doctype": "Sungas Payment Channel", "channel_type": c["channel_type"],
              "terminal_id": c.get("terminal_id"), "virtual_account": c.get("virtual_account"),
              "provider": c["provider"] if frappe.db.exists("Sungas Payment Provider", c["provider"]) else None,
              "plant": c["plant"] if c.get("plant") in plants else None,
              "status": c["status"] if c.get("plant") in plants else "Inactive",
              "collection_account": acc if acc and frappe.db.exists("Sungas Collection Account", acc) else None,
              "register_row": c["register_row"], "note": c.get("note")})
    emps = {k: _employee(v) for k, v in OFFICERS.items()}
    for plant, officer in data["officers"].items():
        if plant not in plants or frappe.db.exists("Sungas Account Officer", plant):
            continue
        e = emps.get(officer)
        ok = bool(e and e.cell_number)
        _ins({"doctype": "Sungas Account Officer", "plant": plant, "account_officer": e.name if ok else None,
              "note": None if ok else f"Register names {officer}. "
              + ("No phone on the Employee record: HR adds it (D-S46); the desk role and a covering officer take "
                 "the cases until then." if e else "No active Employee record found by that name: HR to link.")})
    for e in emps.values():
        if e and e.user_id and not frappe.db.exists("Has Role", {"parent": e.user_id, "role": DESK}):
            u = frappe.get_doc("User", e.user_id)
            u.flags.ignore_permissions = True
            u.add_roles(DESK)
    treasury = _employee(["Dolapo Adebayo"])
    if treasury:
        for plant in frappe.get_all("Sungas Account Officer", filters={"account_officer": ["is", "not set"]}, pluck="name"):
            frappe.db.set_value("Sungas Account Officer", plant, "cover_officer", treasury.name
                                if frappe.db.get_value("Employee", treasury.name, "cell_number") else None)

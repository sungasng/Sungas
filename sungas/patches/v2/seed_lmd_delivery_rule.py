"""Patch 0081: draft Ikeja delivery rule with the Finance-approved seed rates, waiting for the Head of Finance to submit."""
import frappe

SEED = [
    dict(vehicle_class="MDS", label="Bike", base_fee=700, per_km=145, per_min=22, min_charge=800, add_on=250, ceiling=3500,
         payload_kg=100, max_cylinders=2, coverage_km=5, cost_per_km=42.425, wear_per_trip=250, purchase_cost=1600000,
         depreciation_months=36, depreciation_on=1, orders_per_day=8),
    dict(vehicle_class="TDS", label="Tricycle", base_fee=1400, per_km=110, per_min=20, min_charge=2000, add_on=450, ceiling=4500,
         payload_kg=600, max_cylinders=24, coverage_km=5, cost_per_km=75.5, wear_per_trip=400, purchase_cost=5500000,
         depreciation_months=36, depreciation_on=1, orders_per_day=6),
]


def execute():
    frappe.reload_doc("sungas", "doctype", "lmd_delivery_pricing_vehicle")
    frappe.reload_doc("sungas", "doctype", "lmd_delivery_pricing_rule")
    if frappe.db.exists("LMD Delivery Pricing Rule", {"plant": "Ikeja - SCL"}):
        return
    doc = frappe.get_doc({
        "doctype": "LMD Delivery Pricing Rule", "plant": "Ikeja - SCL", "effective_from": "2026-12-25 00:00:00",
        "engine": "v2", "legs": 1, "weight_multiplier": 2, "road_factor": 1.3, "vat_rate": 7.5,
        "busy_enabled": 0, "busy_multiplier": 1.5, "margin_pct": 0, "cost_segments": 4, "delivery_days": 26,
        "reason": "Pricing v2 seed rates approved by Finance (BA brief 20 Dec 2026). Max cylinders and payload to be "
                  "confirmed by the Head of Operations before submitting.",
        "vehicles": SEED,
    })
    doc.flags.ignore_permissions = True
    doc.insert()

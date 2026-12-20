"""Patch 0081: LMD Delivery Pricing Rule -- Finance approves LMD delivery rates; LMD applies the latest approved rule per plant."""
import frappe
from frappe.model.document import Document
from frappe.utils import now_datetime

FINANCE_ROLE = "LPG Head of Finance"


class LMDDeliveryPricingRule(Document):
    def validate(self):
        if not self.requested_by:
            self.requested_by = frappe.session.user
        seen = set()
        for v in self.vehicles:
            if v.vehicle_class in seen:
                frappe.throw(f"Vehicle {v.vehicle_class} is listed twice.")
            seen.add(v.vehicle_class)
            if self.engine == "v2" and (v.ceiling or 0) and (v.min_charge or 0) > v.ceiling:
                frappe.throw(f"{v.label or v.vehicle_class}: minimum is above the ceiling.")
        if (self.legs or 0) <= 0 or (self.weight_multiplier or 0) <= 0:
            frappe.throw("Chargeable legs and weight multiplier must be above zero.")

    def on_update(self):
        if self.docstatus == 0:
            from sungas.utils import bell

            users = frappe.get_all("Has Role", filters={"role": FINANCE_ROLE, "parenttype": "User"}, pluck="parent")
            bell.approval(sorted(set(users)), f"Approve LMD delivery rates for {self.plant} ({self.name})",
                          f"{self.reason or ''}", self.doctype, self.name, state="Pending Head of Finance")

    def before_submit(self):
        if FINANCE_ROLE not in frappe.get_roles() and "System Manager" not in frappe.get_roles():
            frappe.throw("Only the Head of Finance can approve delivery rates.")
        self.approved_by = frappe.session.user
        self.approved_on = now_datetime()


def as_lmd_values(doc) -> dict:
    """The approved rule in LMD's settings shape (backend/lmd/delivery_pricing.py)."""
    veh = {}
    floor = {"margin_pct": doc.margin_pct or 0, "cost_segments": doc.cost_segments or 4, "delivery_days": doc.delivery_days or 26}
    limits = {}
    for v in doc.vehicles:
        veh[v.vehicle_class] = {"label": v.label or v.vehicle_class, "base_fee": v.base_fee, "per_km": v.per_km,
                                "per_min": v.per_min, "min_charge": v.min_charge, "add_on": v.add_on,
                                "ceiling": v.ceiling, "payload_kg": v.payload_kg, "max_cylinders": v.max_cylinders}
        floor[v.vehicle_class] = {"cost_per_km": v.cost_per_km, "wear_per_trip": v.wear_per_trip,
                                  "purchase_cost": v.purchase_cost, "depreciation_months": v.depreciation_months,
                                  "depreciation_on": bool(v.depreciation_on), "orders_per_day": v.orders_per_day}
        limits[v.vehicle_class] = v.coverage_km or 5
    return {"engine": doc.engine, "legs": doc.legs, "weight_multiplier": doc.weight_multiplier,
            "road_factor": doc.road_factor, "vat_rate": doc.vat_rate, "busy_enabled": bool(doc.busy_enabled),
            "busy_multiplier": doc.busy_multiplier, "vehicles": veh, "floor": floor, "distance_limit_km": limits,
            "base_fee": doc.v1_base_fee, "per_km": doc.v1_per_km, "min_charge": doc.v1_min_charge,
            "max_charge": doc.v1_max_charge, "extra_cylinder_factor": doc.v1_extra_cylinder_factor}


@frappe.whitelist()
def approved_rules() -> list:
    """LMD pulls this: the latest approved, effective rule per plant."""
    rows = frappe.get_all("LMD Delivery Pricing Rule", filters={"docstatus": 1, "effective_from": ("<=", now_datetime())},
                          fields=["name", "plant", "effective_from", "approved_by", "approved_on"],
                          order_by="effective_from desc, approved_on desc")
    out, seen = [], set()
    for r in rows:
        if r.plant in seen:
            continue
        seen.add(r.plant)
        doc = frappe.get_doc("LMD Delivery Pricing Rule", r.name)
        out.append({**r, "values": as_lmd_values(doc)})
    return out


@frappe.whitelist()
def mark_applied(name: str):
    frappe.db.set_value("LMD Delivery Pricing Rule", name, "lmd_applied_on", now_datetime(), update_modified=False)

"""Patch 0071 -- a Plant Manager sees only variance cases of her own plant.

Inter-Outlet Variance Case: her plant is the source or the destination.
Transit Loss Variance Case: her plant is the destination.
Cases assigned to her or raised by her stay visible. Heads, Finance, COO and Internal Control see all.
"""
from __future__ import annotations

import frappe

from sungas.overrides.outlet_scope import _is_exempt

FIELDS = {
    "Inter-Outlet Variance Case": ("source_warehouse", "destination_warehouse"),
    "Transit Loss Variance Case": ("destination_warehouse",),
}
EXTRA_EXEMPT = {"Stock Manager", "COO", "Internal Control"}
GIT = {"Goods In Transit - SCL", "Goods in Transit from Suppliers - SCL"}


def _scoped(user: str) -> bool:
    if _is_exempt(user) or user == "Guest":
        return False
    roles = set(frappe.get_roles(user))
    return "LPG Plant Manager" in roles and not roles & EXTRA_EXEMPT


def _plants(user: str) -> list[str]:
    from sungas.lpg_fill import user_plants

    return sorted(user_plants(user) - GIT)


def _query(doctype: str, user: str | None) -> str:
    user = user or frappe.session.user
    if not _scoped(user):
        return ""
    t = f"`tab{doctype}`"
    plants = ", ".join(frappe.db.escape(p) for p in _plants(user)) or "''"
    parts = [f"{t}.`{f}` in ({plants})" for f in FIELDS[doctype]]
    parts += [f"{t}.`owner` = {frappe.db.escape(user)}", f"{t}.`_assign` like {frappe.db.escape('%' + user + '%')}"]
    return "(" + " or ".join(parts) + ")"


def _has(doc, user, doctype: str) -> bool:
    user = user or frappe.session.user
    if not _scoped(user) or doc.get("__islocal"):
        return True
    plants = set(_plants(user))
    return (any(doc.get(f) in plants for f in FIELDS[doctype]) or doc.get("owner") == user
            or user in (doc.get("_assign") or ""))


def iovc_query(user=None):
    return _query("Inter-Outlet Variance Case", user)


def iovc_has_permission(doc, ptype=None, user=None):
    return _has(doc, user, "Inter-Outlet Variance Case")


def tlvc_query(user=None):
    return _query("Transit Loss Variance Case", user)


def tlvc_has_permission(doc, ptype=None, user=None):
    return _has(doc, user, "Transit Loss Variance Case")


# Patch 0087 -- a Plant Manager sees only her own plants' reconciliation cases and day closes.
RECON_EXEMPT = {"Treasury and Plant Cash Control", "LPG Head of Finance", "Accounts Manager", "Internal Control", "COO"}


def _recon_scoped(user: str) -> bool:
    return _scoped(user) and not set(frappe.get_roles(user)) & RECON_EXEMPT


def _recon_query(doctype: str, user, assigned: bool) -> str:
    user = user or frappe.session.user
    if not _recon_scoped(user):
        return ""
    t = f"`tab{doctype}`"
    plants = ", ".join(frappe.db.escape(p) for p in _plants(user)) or "''"
    parts = [f"{t}.`plant` in ({plants})"]
    if assigned:
        parts.append(f"{t}.`assigned_to` = {frappe.db.escape(user)}")
    return "(" + " or ".join(parts) + ")"


def _recon_has(doc, user, assigned: bool) -> bool:
    user = user or frappe.session.user
    if not _recon_scoped(user) or doc.get("__islocal"):
        return True
    return doc.get("plant") in set(_plants(user)) or (assigned and doc.get("assigned_to") == user)


def recon_case_query(user=None):
    return _recon_query("Sungas Reconciliation Case", user, True)


def recon_case_has_permission(doc, ptype=None, user=None):
    return _recon_has(doc, user, True)


def day_close_query(user=None):
    return _recon_query("Sungas Plant Day Close", user, False)


def day_close_has_permission(doc, ptype=None, user=None):
    return _recon_has(doc, user, False)

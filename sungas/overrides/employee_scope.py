"""Patch 0086 -- only HR sees other employees' records.

Anyone else holding the Employee (or Employee Self Service) role sees and opens only
the Employee record linked to their own user. A Plant Manager may still pick any
employee by name in a link dropdown (ID + name only), but cannot open the record.
Server code using frappe.get_all is unaffected.
"""
from __future__ import annotations

import frappe

HR_ROLES = {"HR User", "HR Manager", "System Manager"}
DROPDOWN_ROLES = {"LPG Plant Manager"}
SEARCH_CMDS = {"frappe.desk.search.search_link", "frappe.desk.search.search_widget"}


def _scoped(user: str) -> bool:
    if user == "Administrator":
        return False
    return not set(frappe.get_roles(user) or []) & HR_ROLES


def _dropdown_search(user: str) -> bool:
    cmd = (getattr(frappe.local, "form_dict", None) or {}).get("cmd")
    return cmd in SEARCH_CMDS and bool(set(frappe.get_roles(user) or []) & DROPDOWN_ROLES)


def employee_query(user=None):
    user = user or frappe.session.user
    if not _scoped(user) or _dropdown_search(user):
        return ""
    return f"`tabEmployee`.`user_id` = {frappe.db.escape(user)}"


def employee_has_permission(doc, ptype=None, user=None):
    user = user or frappe.session.user
    if not _scoped(user):
        return True
    return doc.get("user_id") == user

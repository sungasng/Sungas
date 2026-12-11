"""Patch 0078: start everyone with a clean bell -- alerts created before this update are marked read (kept)."""
import frappe


def execute():
    frappe.db.sql("update `tabNotification Log` set `read` = 1 where `read` = 0 and creation < %s",
                  frappe.utils.now_datetime())

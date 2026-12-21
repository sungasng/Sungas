"""Patch 0087c -- daily statements e-mailed by the banks are imported by themselves.

Set up once: an incoming Email Account (default name "Bank Statements", or site config `recon_statement_inbox`)
that receives the banks' scheduled statement e-mails. Every 15 minutes each new CSV / XLSX / XLS attachment is
matched to its Collection Account (by the account number printed in the file, else by the account's sender /
subject settings), a Statement Import is created and queued. Files that cannot be placed are sent to the desk.
"""
from __future__ import annotations

import frappe
from frappe.utils import add_days, now_datetime

EXTS = ("csv", "xlsx", "xls")


def inbox() -> str:
    return frappe.conf.get("recon_statement_inbox") or "Bank Statements"


def account_for(rows, sender: str, subject: str, accounts) -> str | None:
    from sungas.recon_import import statement_account

    printed = statement_account(rows)
    if printed:
        return printed if any(a["name"] == printed for a in accounts) else None
    sender, subject = (sender or "").lower(), (subject or "").lower()
    hits = [a["name"] for a in accounts if a.get("statement_email_from")
            and a["statement_email_from"].lower() in sender
            and (not a.get("statement_email_subject") or a["statement_email_subject"].lower() in subject)]
    return hits[0] if len(hits) == 1 else None


def pick_up():
    if not frappe.db.exists("Email Account", inbox()):
        return
    from sungas.recon_import import rows_from_file
    from sungas.recon_match import notify, role_users

    accounts = frappe.get_all("Sungas Collection Account", filters={"status": ["!=", "Retired"]},
                              fields=["name", "statement_email_from", "statement_email_subject"])
    comms = frappe.get_all("Communication", filters={"email_account": inbox(), "sent_or_received": "Received",
                                                     "creation": [">=", add_days(now_datetime(), -3)]},
                           fields=["name", "sender", "subject"])
    for c in comms:
        for f in frappe.get_all("File", filters={"attached_to_doctype": "Communication", "attached_to_name": c.name},
                                fields=["name", "file_url", "file_name"]):
            if (f.file_name or "").lower().rsplit(".", 1)[-1] not in EXTS:
                continue
            if frappe.db.exists("Sungas Statement Import", {"file": f.file_url}):
                continue
            try:
                content = frappe.get_doc("File", f.name).get_content()
                rows = rows_from_file(f.file_name, content if isinstance(content, bytes) else content.encode())
                acct = account_for(rows, c.sender, c.subject, accounts)
            except Exception:
                frappe.log_error(title=f"Statement e-mail {c.name}")
                acct = None
            if not acct:
                key = f"recon-mail-unplaced:{f.name}"
                if not frappe.cache().get_value(key):
                    frappe.cache().set_value(key, 1, expires_in_sec=7 * 86400)
                    notify(frappe.get_doc("Communication", c.name), role_users(["Treasury and Plant Cash Control"]),
                           f"Statement e-mail not matched to an account: {f.file_name}. Set the account's "
                           "statement sender on its Collection Account, or import it by hand.")
                continue
            doc = frappe.get_doc({"doctype": "Sungas Statement Import", "import_type": "Bank statement",
                                  "collection_account": acct, "file": f.file_url, "status": "Queued",
                                  "log": f"From e-mail: {c.sender} / {c.subject}"[:140]})
            doc.flags.ignore_permissions = True
            doc.insert()
            frappe.enqueue("sungas.recon_import.run_import", queue="long", timeout=1800, import_name=doc.name,
                           job_id=f"sungas-import-{doc.name}", deduplicate=True, enqueue_after_commit=True)
    frappe.db.commit()

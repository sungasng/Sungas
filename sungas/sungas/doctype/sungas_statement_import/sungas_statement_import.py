# Copyright (c) 2026, Manqala and contributors
import frappe
from frappe import _
from frappe.model.document import Document


class SungasStatementImport(Document):
    def validate(self):
        if not (self.file or "").lower().rsplit(".", 1)[-1] in ("csv", "xlsx", "xls"):
            frappe.throw(_("Attach a .csv, .xlsx or .xls file."))


@frappe.whitelist(methods=["POST"])
def start(name: str) -> dict:
    """Queue the import; large statements run in the background."""
    doc = frappe.get_doc("Sungas Statement Import", name)
    doc.check_permission("write")
    if doc.status == "Queued":
        frappe.throw(_("This import is already running."))
    doc.db_set({"status": "Queued", "log": None})
    frappe.enqueue("sungas.recon_import.run_import", queue="long", timeout=1800, import_name=name,
                   job_id=f"sungas-import-{name}", deduplicate=True, enqueue_after_commit=True)
    return {"status": "Queued"}

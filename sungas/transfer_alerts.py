"""Patch 0089: stock transfer alerts between plants -- bell + email + WhatsApp.

Dispatch (plant -> Goods In Transit): the receiving plant's managers are told stock is on the way.
Receipt (Goods In Transit -> plant): the sending plant's managers are told it arrived, and how much.
"""
import frappe
from frappe.utils import flt

GIT = "Goods In Transit - SCL"
FALLBACK_ROLES = ("LPG Head of Operations",)


def _managers(warehouse) -> list[str]:
    row = frappe.db.get_value("Warehouse", warehouse, ["outlet_plant_manager", "outlet_secondary_manager"], as_dict=True) or {}
    users = [u for u in (row.get("outlet_plant_manager"), row.get("outlet_secondary_manager")) if u and "@" in u]
    if not users:
        from sungas.lpg_fill import role_users
        users = role_users(FALLBACK_ROLES)
    return list(dict.fromkeys(u for u in users if u != "Administrator"))


def _kg(doc) -> str:
    return f"{sum(flt(i.qty) for i in doc.items):,.0f} {(doc.items[0].uom if doc.items else 'Kg')}"


def _plant(wh) -> str:
    return (wh or "").replace(" - SCL", "")


def _tell(users, subject, html, doctype, name, wa_label, wa_summary, wa_state):
    from sungas.utils import bell, whatsapp
    users = [u for u in users if u]
    if not users:
        return
    bell.ring(users, subject, html, doctype, name)
    try:
        frappe.sendmail(recipients=users, subject=f"[SCL] {subject}", message=html,
                        reference_doctype=doctype, reference_name=name, now=False)
    except Exception:
        frappe.log_error(frappe.get_traceback(), "sungas.transfer_alerts email")
    link = whatsapp.doc_url(doctype, name)
    for u in users:
        whatsapp.send([u], "sungas_approval_needed", {
            "approver_name": whatsapp.first_name(u), "doc_label": wa_label, "summary": wa_summary,
            "state": wa_state, "link": link}, ref=f"{doctype}:{name}:{wa_state}")


def on_submit(doc, method=None):
    if doc.purpose != "Material Transfer":
        return
    try:
        if doc.to_warehouse == GIT and doc.from_warehouse and doc.from_warehouse != GIT:
            _dispatched(doc)
        elif doc.from_warehouse == GIT and doc.get("outgoing_stock_entry"):
            _received(doc)
    except Exception:
        frappe.log_error(frappe.get_traceback(), "sungas.transfer_alerts")


def _dispatched(doc):
    for r in frappe.get_all("Stock Entry", filters={"outgoing_stock_entry": doc.name, "docstatus": 0},
                            fields=["name", "to_warehouse"]):
        dest, src = _plant(r.to_warehouse), _plant(doc.from_warehouse)
        trip = f" on trip {doc.loading_schedule}" if doc.get("loading_schedule") else ""
        subject = f"Stock on the way to {dest}: {_kg(doc)} from {src}"
        html = (f"<p><b>{_kg(doc)}</b> left <b>{src}</b> for <b>{dest}</b>{trip} ({doc.name}).</p>"
                f"<p>When it arrives: count it, open receipt <b>{r.name}</b>, enter what you actually received "
                "and Submit. Any shortage opens a variance case automatically.</p>")
        _tell(_managers(r.to_warehouse), subject, html, "Stock Entry", r.name,
              f"Stock receipt {r.name}", f"{_kg(doc)} from {src} is on the way to {dest}{trip}.",
              "Count it on arrival, then Submit the receipt")


def _received(doc):
    out = frappe.db.get_value("Stock Entry", doc.outgoing_stock_entry, ["from_warehouse", "owner"], as_dict=True)
    if not out:
        return
    sent = sum(flt(q) for q in frappe.get_all("Stock Entry Detail", filters={"parent": doc.outgoing_stock_entry}, pluck="qty"))
    got = sum(flt(i.qty) for i in doc.items)
    src, dest = _plant(out.from_warehouse), _plant(doc.to_warehouse)
    gap = sent - got
    note = f" -- {gap:,.0f} short, a variance case is open" if gap > 0.0001 else (" -- in full" if abs(gap) < 0.0001 else "")
    subject = f"Stock received at {dest}: {got:,.0f} of {sent:,.0f} sent from {src}{note}"
    html = (f"<p><b>{dest}</b> received <b>{got:,.0f}</b> of the <b>{sent:,.0f}</b> sent from <b>{src}</b> "
            f"({doc.outgoing_stock_entry} &rarr; {doc.name}){note}.</p>")
    users = _managers(out.from_warehouse) + [out.owner]
    _tell(list(dict.fromkeys(users)), subject, html, "Stock Entry", doc.name,
          f"Stock transfer {doc.outgoing_stock_entry}", f"{dest} received {got:,.0f} of {sent:,.0f} from {src}{note}.",
          "Received")

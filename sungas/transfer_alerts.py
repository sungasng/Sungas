"""Patch 0089: stock transfer alerts between plants -- bell + email + WhatsApp.

Dispatch (plant -> Goods In Transit): the receiving plant's managers are told stock is on the way.
Receipt (Goods In Transit -> plant): the sending plant's managers are told it arrived, and how much.
"""
import frappe
from frappe.utils import flt

GIT = "Goods In Transit - SCL"
FALLBACK_ROLES = ("LPG Head of Operations",)
HOO_ROLES = ("LPG Head of Operations",)
OVERRIDE_ROLES = ("LPG Head of Operations", "COO")
POLICY = "Sungas Procurement Policy"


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
    if doc.purpose != "Material Transfer" or _supplier_leg(doc):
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


def _supplier_leg(doc) -> bool:
    return bool(doc.get("is_pr_discharge") or doc.get("pr_reference") or doc.get("pr_reference_new"))


def _is_receipt(doc) -> bool:
    return (doc.purpose == "Material Transfer" and bool(doc.get("outgoing_stock_entry"))
            and doc.from_warehouse == GIT and not _supplier_leg(doc))


def _dest(doc):
    return doc.to_warehouse or next((i.t_warehouse for i in doc.items if i.t_warehouse), None)


def _own_managers(warehouse) -> list[str]:
    row = frappe.db.get_value("Warehouse", warehouse, ["outlet_plant_manager", "outlet_secondary_manager"], as_dict=True) or {}
    return [u for u in (row.get("outlet_plant_manager"), row.get("outlet_secondary_manager")) if u]


def check_receiver(doc, method=None):
    """Patch 0090: a receipt is submitted at the plant that received the stock, by its own managers."""
    if not _is_receipt(doc):
        return
    user, dest = frappe.session.user, _dest(doc)
    if user == "Administrator" or user in _own_managers(dest):
        return
    roles = set(frappe.get_roles(user))
    from sungas.lpg_fill import role_users
    plant = _plant(dest)
    if roles & set(OVERRIDE_ROLES):
        _tell_later(role_users(HOO_ROLES), f"Receipt at {plant} submitted by {user} on the plant's behalf",
                    f"<p>{user} (Head of Operations / COO) submitted receipt {doc.name} for {plant}, "
                    "which is not their plant.</p>", doc.name)
        return
    _tell_later(role_users(HOO_ROLES), f"Blocked: {user} tried to receive stock for {plant}",
                f"<p><b>{user}</b> tried to Submit receipt <b>{doc.name}</b> for <b>{plant}</b>, "
                "but is not that plant's Plant Manager or secondary manager. It was refused.</p>", doc.name)
    frappe.throw(f"Only {plant}'s Plant Manager or secondary manager can receive this stock "
                 f"({', '.join(_own_managers(dest)) or 'none set on the Warehouse'}). "
                 "The Head of Operations has been told.", title="Not your plant")


def _tell_later(users, subject, html, name):
    """Sent from a background job so the alert survives the refused (rolled-back) submit."""
    frappe.enqueue("sungas.transfer_alerts._tell_job", users=users, subject=subject, html=html, name=name,
                   enqueue_after_commit=False)


def _tell_job(users, subject, html, name):
    _tell(users, subject, html, "Stock Entry", name, f"Stock receipt {name}", subject, "Head of Operations to review")
    frappe.db.commit()


def _already(name, marker) -> bool:
    return bool(frappe.db.exists("Notification Log", {"document_type": "Stock Entry", "document_name": name,
                                                      "subject": ["like", f"{marker}%"]}))


def overdue_receipts():
    """Patch 0090 (hourly): draft inter-plant receipts past the SLA -> Plant Manager; past 2x -> Head of Operations."""
    from frappe.utils import now_datetime, time_diff_in_hours
    from sungas.lpg_fill import role_users
    sla = frappe.db.get_single_value(POLICY, "interplant_receipt_sla_hours")
    sla = 4 if sla is None else int(sla)
    if sla <= 0:
        return
    for r in frappe.get_all("Stock Entry", filters={"docstatus": 0, "purpose": "Material Transfer",
                                                    "from_warehouse": GIT, "outgoing_stock_entry": ["is", "set"],
                                                    "is_pr_discharge": ["!=", 1]},
                            fields=["name", "to_warehouse", "outgoing_stock_entry", "creation"], limit=500):
        hours = time_diff_in_hours(now_datetime(), r.creation)
        if hours < sla:
            continue
        plant = _plant(r.to_warehouse)
        late = f"{hours:.0f} h"
        if not _already(r.name, "Overdue receipt"):
            _tell(_managers(r.to_warehouse), f"Overdue receipt at {plant}: {r.name}, waiting {late}",
                  f"<p>Stock sent to <b>{plant}</b> ({r.outgoing_stock_entry}) has waited {late}, past the "
                  f"{sla} h limit. Count it and Submit receipt <b>{r.name}</b> now.</p>", "Stock Entry", r.name,
                  f"Stock receipt {r.name}", f"Stock for {plant} has waited {late} (limit {sla} h).",
                  "Overdue: count and Submit now")
        if hours >= 2 * sla and not _already(r.name, "Escalated receipt"):
            _tell(role_users(HOO_ROLES), f"Escalated receipt at {plant}: {r.name}, waiting {late}",
                  f"<p>{plant} has not received stock sent {late} ago ({r.outgoing_stock_entry} &rarr; {r.name}); "
                  f"limit {sla} h. Follow up with the Plant Manager.</p>", "Stock Entry", r.name,
                  f"Stock receipt {r.name}", f"{plant} has not received stock sent {late} ago (limit {sla} h).",
                  "Escalated to Head of Operations")
    frappe.db.commit()

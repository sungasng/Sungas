"""Patch 0088: Sungas Academy -- the ERP training curriculum inside ERPNext (Frappe Learning app).

The User Manual is the curriculum. build() creates any missing course / chapter / lesson on every
migrate (never overwrites edited lessons), so videos and text added by trainers are kept.
Each lesson can name the screens it helps with (field "Show on screens"), and help_for() feeds the
"How to" button on those screens and on the POS page.
"""
import json

import frappe

CATEGORY = "ERP Training"
VIDEO_SOON = ("*Video coming soon.* Trainers: Edit this lesson, click + and choose Upload, pick the MP4. "
              "Uploads are private: only signed-in staff can watch.")
VIDEO_MAX_MB = 500  # site upload limit raised to this so training videos fit

# (course, intro, [(chapter, [(lesson, screens, manual_ref, steps)])])
CURRICULUM = [
    ("ERP Basics for Everyone", "Sign in, find your way around, your own records and approving from WhatsApp.", [
        ("Getting started", [
            ("Signing in and your home page", "", "User Manual §1, §2.1", []),
            ("Finding a record and using filters", "", "User Manual §14", []),
            ("Your own employee record", "Employee", "User Manual §12.19", []),
        ]),
        ("Approvals and alerts", [
            ("Approving from ERPNext and from WhatsApp", "", "User Manual §12.12, §12.24", []),
            ("Reading your notifications", "", "User Manual §12.24", []),
        ]),
    ]),
    ("Cashier at the Till (POS Awesome)", "Everything a cashier does from opening the till to handing over the cash.", [
        ("Opening the till", [
            ("Opening a shift and the opening cash", "posapp, POS Opening Shift", "User Manual §2.2, §4.1", []),
        ]),
        ("Selling", [
            ("A full cylinder refill sale", "posapp, POS Invoice", "User Manual §2.3, §4.2", []),
            ("Part refill (less than the cylinder's full size)", "posapp, POS Invoice", "User Manual §2.3", [
                "The customer brings a cylinder, for example 12.5 kg, but wants less than its full size: "
                "there is still gas in it, or they have limited cash.",
                "On the POS Awesome page, select **Part refill**.",
                "Enter **either** the kg wanted **or** the amount of cash; the other is worked out for you.",
                "Save the line. Add any other items.",
                "Continue to **Payment**, receive the payment and print the receipt.",
            ]),
            ("Selling a new cylinder and accessories", "posapp, POS Invoice", "User Manual §2.3", []),
            ("Taking card, transfer and part payments", "posapp, POS Invoice", "User Manual §4.2", []),
            ("Creating or finding a customer", "posapp, Customer", "User Manual §2.3", []),
            ("When the till is offline", "posapp", "User Manual §2.5", []),
        ]),
        ("Mistakes and cancellations", [
            ("Asking for a receipt to be cancelled", "posapp, POS Invoice", "User Manual §12.10", []),
        ]),
        ("Closing the till", [
            ("Closing a shift, cash variance and handover", "posapp, POS Closing Shift", "User Manual §4.3-4.5, §5, §12.10", []),
        ]),
    ]),
    ("Plant Operations", "The Plant Manager's day: readings, stock in and out, checks, deposits and the day close.", [
        ("Opening the plant", [
            ("Day open readings (tanks and dispensers)", "Sungas Plant Reading", "User Manual §12.26", []),
        ]),
        ("Stock in and out", [
            ("Receiving stock from other plants", "Stock Entry", "User Manual §9.2-9.3, §12.29", [
                "Example: Aseese sends 3,000 kg to Itele. When Aseese dispatches, ERPNext moves the stock into "
                "Goods In Transit and creates a draft receipt for Itele.",
                "Itele's Plant Manager gets a bell, an email and a WhatsApp: \"Stock on the way to Itele: 3,000 Kg "
                "from Aseese\". Open the link. If you missed it: Stock Entry list, filter To Warehouse = your plant "
                "and Status = Draft.",
                "When the truck arrives, count the stock: weigh it, or read the tank before and after discharge.",
                "In the draft receipt, check the From (Goods In Transit) and To (your plant) warehouses and the item.",
                "In each row, change Qty to what you actually received. Do not copy the dispatched figure.",
                "Save, then Submit. Only your plant's Plant Manager or secondary manager can Submit; anyone else is "
                "refused and the Head of Operations is told.",
                "If you received less than was sent: up to 0.5% is posted as transit loss automatically. Above "
                "0.5%, the Head of Operations must sign off and a variance case opens for you to explain.",
                "Aseese's managers and the dispatcher are told what arrived. Receive within the receipt time limit "
                "(Inter-Plant Receipt SLA, default 4 hours): after it you get a reminder, after twice that the Head "
                "of Operations is told.",
            ]),
            ("Receiving a supplier delivery", "Purchase Receipt", "User Manual §9.1", []),
            ("Sending stock to another plant", "Stock Entry", "User Manual §9.2-9.3", []),
            ("Stock that is not enough on screen", "Stock Entry, Delivery Note", "User Manual §12.5, §9.6", []),
            ("Stock count and adjustment", "Stock Reconciliation", "User Manual §9.4", []),
        ]),
        ("Closing the plant", [
            ("Day close readings and the daily stock check", "Sungas Plant Reading, Sungas Stock Check", "User Manual §12.26", []),
            ("Confirming cash handover and banking the cash", "Sungas Bank Deposit", "User Manual §12.10, §12.26", []),
            ("Close My Day", "Sungas Plant Day Close", "User Manual §12.20; Reconciliation Guide §5", []),
        ]),
        ("Cases and approvals", [
            ("Variance and reconciliation cases for your plant", "Sungas Reconciliation Case", "User Manual §12.9, §12.17", []),
        ]),
    ]),
    ("Pricing", "How prices are set and changed.", [
        ("Prices", [
            ("How the price is picked", "Item Price", "User Manual §3.1-3.3", []),
            ("Asking for a price change", "Price Change Request", "User Manual §3.5", []),
        ]),
    ]),
    ("Finance and Reconciliation", "Daily, weekly and monthly reconciliation for the Finance team.", [
        ("Every day", [
            ("Importing bank and provider statements", "Sungas Statement Import", "User Manual §12.16; Reconciliation Guide §2", []),
            ("The reconciliation dashboard", "Sungas Reconciliation Case", "User Manual §12.18; Reconciliation Guide §6", []),
            ("Working and approving cases", "Sungas Reconciliation Case", "User Manual §12.17; Reconciliation Guide §4", []),
            ("Payments still missing from ERPNext", "Payment Entry, Journal Entry", "User Manual §12.25", []),
        ]),
        ("Every week and month", [
            ("Our own accounts, sweeps and transfers", "Sungas Collection Account", "User Manual §12.23; Reconciliation Guide §3a", []),
            ("The Monday pack and the day close scorecard", "", "User Manual §12.18, §12.21", []),
        ]),
    ]),
    ("Last-Mile Delivery (LMD)", "Orders, riders and payments on the LMD Desk.", [
        ("Desk", [
            ("Taking and assigning an order", "", "LMD User Manual", []),
            ("Following a delivery and the customer messages", "", "LMD User Manual", []),
        ]),
        ("Riders", [
            ("The rider app: pick up, refill and deliver", "", "LMD User Manual", []),
        ]),
    ]),
    ("HR and Payroll", "For the HR team: staff records, leave and payroll.", [
        ("People", [
            ("Employee records and privacy", "Employee", "HR Manual; User Manual §12.19", []),
            ("Leave and attendance", "Leave Application, Attendance", "HR Manual", []),
        ]),
        ("Payroll", [
            ("Running payroll", "Payroll Entry, Salary Slip", "HR Manual; User Manual §12.13", []),
        ]),
    ]),
]


def _body(steps, ref):
    out = []
    if steps:
        out += ["### Steps"] + [f"{i}. {t}" for i, t in enumerate(steps, 1)]
    else:
        out += ["*Steps to be written from the manual section below.*"]
    out += ["", f"**Read more:** {ref}", "", VIDEO_SOON]
    return "\n".join(out)


def _content(steps, ref):
    blocks = [{"type": "header", "data": {"text": "Steps", "level": 3}}]
    if steps:
        blocks.append({"type": "list", "data": {"style": "ordered", "items": steps}})
    else:
        blocks = [{"type": "paragraph", "data": {"text": "<i>Steps to be written from the manual section below.</i>"}}]
    blocks += [{"type": "paragraph", "data": {"text": f"<b>Read more:</b> {ref}"}},
               {"type": "paragraph", "data": {"text": "<i>Video coming soon.</i>"}}]
    return json.dumps({"time": 0, "blocks": blocks, "version": "2.29.0"})


def _ensure_field():
    if not frappe.db.exists("Custom Field", "Course Lesson-sungas_help_for"):
        frappe.get_doc({"doctype": "Custom Field", "dt": "Course Lesson", "fieldname": "sungas_help_for",
                        "label": "Show on screens", "fieldtype": "Small Text", "insert_after": "title",
                        "description": "Screens whose 'How to' button opens this lesson, comma separated "
                                       "(e.g. Stock Entry, posapp)."}).insert(ignore_permissions=True)


def build():
    """Idempotent: adds missing courses / chapters / lessons, never edits existing ones.
    Never breaks a migrate: any problem is logged (Error Log 'sungas.training.build')."""
    if "lms" not in frappe.get_installed_apps():
        return
    try:
        _build()
    except Exception:
        frappe.db.rollback()
        frappe.log_error(frappe.get_traceback(), "sungas.training.build")


def _build():
    _ensure_field()
    if (frappe.db.get_single_value("System Settings", "max_file_size") or 0) < VIDEO_MAX_MB:
        frappe.db.set_single_value("System Settings", "max_file_size", VIDEO_MAX_MB)
    if frappe.db.exists("DocType", "LMS Category") and not frappe.db.exists("LMS Category", CATEGORY):
        frappe.get_doc({"doctype": "LMS Category", "category": CATEGORY}).insert(ignore_permissions=True)
    for title, intro, chapters in CURRICULUM:
        name = frappe.db.get_value("LMS Course", {"title": title})
        course = frappe.get_doc("LMS Course", name) if name else frappe.get_doc({
            "doctype": "LMS Course", "title": title, "short_introduction": intro, "description": intro,
            "published": 1, "category": CATEGORY, "instructors": [{"instructor": "Administrator"}],
        }).insert(ignore_permissions=True)
        for ch_title, lessons in chapters:
            ch_name = frappe.db.get_value("Course Chapter", {"course": course.name, "title": ch_title})
            if not ch_name:
                ch_name = frappe.get_doc({"doctype": "Course Chapter", "course": course.name,
                                          "title": ch_title}).insert(ignore_permissions=True).name
                course.append("chapters", {"chapter": ch_name})
                course.save(ignore_permissions=True)
            chapter = frappe.get_doc("Course Chapter", ch_name)
            for ls_title, screens, ref, steps in lessons:
                if frappe.db.exists("Course Lesson", {"chapter": ch_name, "title": ls_title}):
                    continue
                ls = frappe.get_doc({"doctype": "Course Lesson", "chapter": ch_name, "course": course.name,
                                     "title": ls_title, "body": _body(steps, ref), "content": _content(steps, ref),
                                     "sungas_help_for": screens}).insert(ignore_permissions=True)
                chapter.append("lessons", {"lesson": ls.name})
                chapter.save(ignore_permissions=True)
    frappe.db.commit()


def _lesson_url(lesson):
    course = frappe.get_doc("LMS Course", lesson.course)
    ci = next((r.idx for r in course.chapters if r.chapter == lesson.chapter), None)
    li = frappe.db.get_value("Lesson Reference", {"parent": lesson.chapter, "lesson": lesson.name}, "idx")
    if frappe.get_meta("Course Lesson").has_field("content"):  # current Learning app
        return f"/lms/courses/{course.name}/learn/{ci}-{li}" if ci and li else f"/lms/courses/{course.name}"
    return f"/courses/{course.name}/learn/{ci}.{li}" if ci and li else f"/courses/{course.name}"  # 2023 release


@frappe.whitelist()
def help_for(screen: str):
    """Lessons tagged for this screen (a DocType name or a page route such as 'posapp')."""
    if "lms" not in frappe.get_installed_apps() or not screen:
        return []
    out = []
    for l in frappe.get_all("Course Lesson", filters={"sungas_help_for": ["like", f"%{screen}%"]},
                            fields=["name", "title", "course", "chapter", "youtube", "sungas_help_for"], limit=10):
        if screen.lower() not in [s.strip().lower() for s in (l.sungas_help_for or "").split(",")]:
            continue
        out.append({"title": l.title, "url": _lesson_url(l), "has_video": bool(l.youtube)})
    return out

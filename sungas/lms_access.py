"""Patch 0108: staff can watch private training videos / read private manuals placed in an LMS lesson.

Frappe lets only the uploader open a private, unattached file, so every other learner got a blank player.
Returns None (Frappe decides) for anything that is not a private media/PDF file used in a Course Lesson."""
import frappe

LESSON_MEDIA = (".mp4", ".webm", ".m4v", ".mov", ".pdf")


def file_has_permission(doc, ptype=None, user=None, debug=False):
    user = user or frappe.session.user
    url = doc.file_url or ""
    if user == "Guest" or ptype not in ("read", "select") or not doc.is_private:
        return None
    if not url.lower().endswith(LESSON_MEDIA):
        return None
    pattern = f"%{url.replace('%', '!%').replace('_', '!_')}%"
    used = frappe.db.sql("""select name from `tabCourse Lesson`
                            where body like %(p)s escape '!' limit 1""",
                         {"p": pattern})
    return True if used else None

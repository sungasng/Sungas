"""Patch 0108a: staff can watch private training videos / read private manuals placed in an LMS lesson.

Frappe serves /private/files/... only if File.is_downloadable() (uploader, or read access to the document
it is attached to), and that check skips has_permission hooks, so learners got "Forbidden" / a 0:00 player.
A private MP4/WebM/MOV/PDF used in a Course Lesson body is now downloadable by any signed-in user."""
import frappe
from frappe.core.doctype.file.file import File

LESSON_MEDIA = (".mp4", ".webm", ".m4v", ".mov", ".pdf")


def used_in_lesson(file_url):
    if not (file_url or "").lower().endswith(LESSON_MEDIA):
        return False
    pattern = f"%{file_url.replace('%', '!%').replace('_', '!_')}%"
    return bool(frappe.db.sql("select name from `tabCourse Lesson` where body like %(p)s escape '!' limit 1",
                              {"p": pattern}))


class SungasFile(File):
    def is_downloadable(self):
        if super().is_downloadable():
            return True
        return frappe.session.user != "Guest" and bool(self.is_private) and used_in_lesson(self.file_url)

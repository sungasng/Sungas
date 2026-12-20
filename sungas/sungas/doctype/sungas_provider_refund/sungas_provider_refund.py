# Copyright (c) 2026, Manqala and contributors
from frappe.model.document import Document


class SungasProviderRefund(Document):
    def validate(self):
        self.same_person = int(bool(self.released_by) and self.released_by == self.signed_by)

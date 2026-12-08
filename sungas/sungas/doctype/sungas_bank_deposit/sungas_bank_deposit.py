from frappe.model.document import Document

from sungas import bank_deposit


class SungasBankDeposit(Document):
    def validate(self):
        bank_deposit.validate(self)

    def on_submit(self):
        bank_deposit.on_submit(self)

    def on_cancel(self):
        bank_deposit.on_cancel(self)

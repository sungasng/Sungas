"""Patch 0094: draft salary slips made before approval (0091) must not block the COO's approval.

HRMS refuses to submit a Payroll Entry when slips already exist for the period ("Duplicate Entry"),
because normally slips are only made on submit. Slips that belong to this same Payroll Entry are expected;
slips from any other payroll for the same dates still block, as before."""
import frappe
from frappe import _
from frappe.utils import comma_and, get_link_to_form
from hrms.payroll.doctype.payroll_entry.payroll_entry import PayrollEntry


class PayrollEntryOverride(PayrollEntry):
    def validate(self):
        super().validate()
        # Patch 0097: salaries are a cost of the month worked (accrual basis), not of the day they are approved.
        if self.posting_date and self.start_date and self.end_date and not (
                str(self.start_date) <= str(self.posting_date) <= str(self.end_date)):
            frappe.throw(_("Posting Date must fall inside the payroll period ({0} to {1}), normally its last day.")
                         .format(frappe.format_value(self.start_date, "Date"), frappe.format_value(self.end_date, "Date")),
                         title=_("Posting Date outside the payroll month"))

    @frappe.whitelist(methods=["POST"])
    def make_bank_entry(self, for_withheld_salaries=False):
        """Patch 0106: one bank entry per payroll, made by Finance. Each click used to create another draft."""
        from sungas.payroll.bank_upload import BANK_UPLOAD_ROLES
        if not set(frappe.get_roles()) & set(BANK_UPLOAD_ROLES):
            frappe.throw(_("Only Finance (Head of Finance / Accounts Manager) can make the salary bank entry."),
                         frappe.PermissionError)
        if not int(for_withheld_salaries or 0):
            existing = existing_bank_entries(self.name)
            if existing:
                frappe.throw(_("A bank entry already exists for this payroll: {0}. Open it (submit it, or delete it "
                               "if it is a duplicate) instead of making another.").format(", ".join(existing)),
                             title=_("Bank entry already made"))
        return super().make_bank_entry(for_withheld_salaries=for_withheld_salaries)

    def make_accrual_jv_entry(self, submitted_salary_slips):
        """Patch 0097: one journal per run as in the Requirements Brief 7.4A (see sungas.payroll.posting)."""
        from sungas.payroll.posting import accrual_lines, build_rows, tax_state_field
        self.check_permission("write")
        slips = [s.name if hasattr(s, "name") else s for s in submitted_salary_slips]
        rows, _net = build_rows(accrual_lines(self, slips), self.cost_center, self.payroll_payable_account,
                                (self.doctype, self.name), tax_state_field())
        return self.make_journal_entry(rows, [frappe.get_cached_value("Company", self.company, "default_currency")],
                                       self.payroll_payable_account, voucher_type="Journal Entry",
                                       user_remark=_("Accrual Journal Entry for salaries from {0} to {1}").format(
                                           self.start_date, self.end_date),
                                       submit_journal_entry=True, submitted_salary_slips=submitted_salary_slips)

    def _other_slips(self):
        if not self.employees:
            return []
        return frappe.get_all("Salary Slip", fields=["employee", "name"], filters={
            "employee": ["in", [e.employee for e in self.employees]], "start_date": self.start_date,
            "end_date": self.end_date, "docstatus": ["!=", 2], "payroll_entry": ["!=", self.name]})

    def validate_existing_salary_slips(self):
        other = self._other_slips()
        if other:
            frappe.throw(_("Salary Slip already exists in another payroll for {0} for the given dates").format(
                comma_and([frappe.bold(d.employee) for d in other])) + "<br><br>" + _("Reference: {0}").format(
                comma_and([get_link_to_form("Salary Slip", d.name) for d in other])), title=_("Duplicate Entry"))

    def on_cancel(self):
        frappe.flags.sungas_payroll_cancel = True
        try:
            super().on_cancel()
        finally:
            frappe.flags.sungas_payroll_cancel = False

    def on_submit(self):
        own = set(frappe.get_all("Salary Slip", filters={"payroll_entry": self.name, "docstatus": ["!=", 2]},
                                 pluck="employee"))
        if own and own >= {e.employee for e in self.employees}:
            self.db_set({"status": "Submitted", "salary_slips_created": 1, "error_message": ""})
            return
        super().on_submit()


HR_ROLES = ("HR Manager", "HR User", "System Manager")
REBUILD_STATES = ("Draft", "Rejected", None, "")


@frappe.whitelist()
def rebuild_slips(payroll_entry: str):
    """Patch 0095: after a fix (salary rule, assignment, attendance), delete this payroll's draft slips and make
    them again in one go. Only HR, only while the payroll is Draft or Rejected."""
    if not set(frappe.get_roles()) & set(HR_ROLES):
        frappe.throw(_("Only HR can rebuild salary slips."), frappe.PermissionError)
    pe = frappe.get_doc("Payroll Entry", payroll_entry)
    if pe.docstatus != 0 or pe.get("workflow_state") not in REBUILD_STATES:
        frappe.throw(_("Slips can only be rebuilt while the payroll is Draft or Rejected (now: {0}).").format(
            pe.get("workflow_state")))
    if frappe.db.exists("Salary Slip", {"payroll_entry": pe.name, "docstatus": 1}):
        frappe.throw(_("Some slips of this payroll are already submitted; they cannot be rebuilt."))
    drafts = frappe.get_all("Salary Slip", filters={"payroll_entry": pe.name, "docstatus": 0}, pluck="name")
    for name in drafts:
        frappe.delete_doc("Salary Slip", name, ignore_permissions=True, delete_permanently=True)
    pe.db_set({"salary_slips_created": 0, "status": "Draft", "error_message": ""})
    pe.add_comment("Info", _("Rebuilt salary slips: {0} draft slips deleted and made again by {1}.").format(
        len(drafts), frappe.session.user))
    frappe.db.commit()
    pe.reload()
    pe.create_salary_slips()
    return len(drafts)


def classify_coverage(on_list, active, ssa_from, start, end):
    """Patch 0100: why each active staff member is or is not on this payroll."""
    out = {"on_list": len(on_list), "missing": [], "left": [], "no_structure": [], "not_joined": []}
    for e in active:
        if e["name"] in on_list:
            continue
        if e.get("relieving_date") and str(e["relieving_date"]) < str(start):
            out["left"].append(e["name"])
        elif e.get("date_of_joining") and str(e["date_of_joining"]) > str(end):
            out["not_joined"].append(e["name"])
        elif not ssa_from.get(e["name"]) or str(ssa_from[e["name"]]) > str(end):
            out["no_structure"].append(e["name"])
        else:
            out["missing"].append(e["name"])
    return out


@frappe.whitelist()
def employee_coverage(payroll_entry: str):
    pe = frappe.get_doc("Payroll Entry", payroll_entry)
    pe.check_permission("read")
    active = frappe.get_all("Employee", filters={"status": "Active", "company": pe.company},
                            fields=["name", "relieving_date", "date_of_joining"], limit_page_length=0)
    ssa_from = {}
    for a in frappe.get_all("Salary Structure Assignment", filters={"docstatus": 1, "company": pe.company},
                            fields=["employee", "from_date"], order_by="from_date asc", limit_page_length=0):
        ssa_from.setdefault(a.employee, a.from_date)
    return classify_coverage({r.employee for r in pe.employees}, active, ssa_from, pe.start_date, pe.end_date)


def existing_bank_entries(payroll_entry):
    parents = frappe.get_all("Journal Entry Account", filters={"reference_type": "Payroll Entry",
                                                               "reference_name": payroll_entry}, pluck="parent")
    return frappe.get_all("Journal Entry", filters={"name": ["in", list(set(parents)) or [""]],
                                                    "voucher_type": "Bank Entry", "docstatus": ["<", 2]}, pluck="name")

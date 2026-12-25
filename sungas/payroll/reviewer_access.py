"""Patch 0096: Internal Control and the COO can open the payroll and its draft salary slips before approving.

Before this only HR could read Payroll Entry / Salary Slip, so the reviewers could not see what they approved
(and could not apply the workflow action, which needs write; the COO's Approve also needs submit).
Runs on every migrate; only adds what is missing."""
import frappe

PERMS = {
    ("Payroll Entry", "Internal Control"): dict(read=1, write=1, print=1, export=1, report=1),
    ("Payroll Entry", "COO"): dict(read=1, write=1, submit=1, print=1, export=1, report=1),
    ("Salary Slip", "Internal Control"): dict(read=1, print=1, export=1, report=1),
    ("Salary Slip", "COO"): dict(read=1, print=1, export=1, report=1),
    # Patch 0105: Finance submits the salary slips (which posts the payroll journal) and makes the bank entry once
    # the COO has approved; before this only HR could even open the payroll.
    ("Payroll Entry", "LPG Head of Finance"): dict(read=1, write=1, submit=1, print=1, export=1, report=1),
    ("Payroll Entry", "Accounts Manager"): dict(read=1, write=1, submit=1, print=1, export=1, report=1),
    ("Salary Slip", "LPG Head of Finance"): dict(read=1, write=1, submit=1, print=1, export=1, report=1),
    ("Salary Slip", "Accounts Manager"): dict(read=1, write=1, submit=1, print=1, export=1, report=1),
    # Patch 0099: the Payroll Entry form looks up its Bank Account link (Payment Account is fetched from it); HR and
    # the reviewers got 'No permission for Bank Account' on save. 'select' lets the link resolve without opening records.
    ("Bank Account", "HR Manager"): dict(select=1),
    ("Bank Account", "HR User"): dict(select=1),
    ("Bank Account", "Internal Control"): dict(select=1),
    ("Bank Account", "COO"): dict(select=1),
    # Patch 0109: the COO approves pay changes by submitting the Salary Structure Assignment HR drafted.
    ("Salary Structure Assignment", "COO"): dict(read=1, write=1, submit=1, cancel=1, print=1, export=1, report=1),
    # Patch 0111: HR bulk-loads overtime and deductions (Additional Salary) through Data Import -- own imports only.
    ("Data Import", "HR User"): dict(read=1, write=1, create=1, if_owner=1),
    ("Data Import", "HR Manager"): dict(read=1, write=1, create=1, if_owner=1),
    ("Additional Salary", "HR User"): {"import": 1},
}
# Patch 0102: Employee bank fields were moved to permission level 1 (privacy) but no role was given level 1, so
# nobody could see or enter bank details and imports silently dropped them. HR gets level 1 on Employee.
LEVEL1 = {
    ("Employee", "HR Manager"): dict(read=1, write=1),
    ("Employee", "HR User"): dict(read=1, write=1),
}
REVIEWER_ROLES = ("Internal Control", "COO")


def ensure():
    from frappe.permissions import add_permission, update_permission_property
    for (dt, role), rights in PERMS.items():
        if not frappe.db.exists("Role", role):
            continue
        if not frappe.db.exists("Custom DocPerm", {"parent": dt, "role": role, "permlevel": 0}):
            add_permission(dt, role, 0)
        for prop, val in rights.items():
            update_permission_property(dt, role, 0, prop, val)
    for (dt, role), rights in LEVEL1.items():
        if not frappe.db.exists("Role", role):
            continue
        if not frappe.db.exists("Custom DocPerm", {"parent": dt, "role": role, "permlevel": 1}):
            add_permission(dt, role, 1)
        for prop, val in rights.items():
            update_permission_property(dt, role, 1, prop, val)
    unrestrict_reviewers()


def unrestrict_reviewers():
    """HRMS gives every staff login a User Permission on their own Employee that applies to all doctypes,
    which would limit a reviewer to their own payslip. For reviewers it is narrowed to the Employee doctype
    (patch 0086 already keeps Employee records private)."""
    users = set(frappe.get_all("Has Role", filters={"role": ["in", REVIEWER_ROLES], "parenttype": "User"},
                               pluck="parent"))
    for up in frappe.get_all("User Permission", filters={"user": ["in", list(users) or [""]], "allow": "Employee",
                                                         "apply_to_all_doctypes": 1}, pluck="name"):
        frappe.db.set_value("User Permission", up, {"apply_to_all_doctypes": 0, "applicable_for": "Employee"})
    frappe.clear_cache()


def ensure_resubmit_transition():
    """Patch 0104: after a rejection and Rebuild Salary Slips, HR forwards the payroll to Internal Control again."""
    wf = "Sungas Payroll Approval"
    if not frappe.db.exists("Workflow", wf) or frappe.db.exists(
            "Workflow Transition", {"parent": wf, "state": "Rejected", "next_state": "Internal Control Review"}):
        return
    doc = frappe.get_doc("Workflow", wf)
    doc.append("transitions", {"state": "Rejected", "action": "Forward to Internal Control",
                               "next_state": "Internal Control Review", "allowed": "HR Manager",
                               "allow_self_approval": 1})
    doc.save(ignore_permissions=True)

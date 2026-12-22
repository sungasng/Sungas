"""Patch 0097: payroll journal as in the Requirements Brief 7.4A.

One journal per payroll run, no employee party:
  Dr earnings (9101 / 9107) and employer costs (9247 pension, 9108 NSITF, 9102 HMO, 9248 ITF) by the employee's plant cost
     centre, Branch and Sungas Region;
  Cr deductions (6212 PAYE, 6211 pension, 2605 loans, 6222/6223 co-op, 6221 HMO) and the employer-cost payables
     (6211, 6209, 6221, 6226 ITF) with no plant cost centre; PAYE lines carry the Tax State dimension;
  Cr 6207 Salary Control Account with net pay. Paying the bank file clears 6207."""
from collections import defaultdict

import frappe
from frappe import _
from frappe.utils import flt

# statistical component -> (expense account no., payable account no.)
EMPLOYER_COSTS = {"Pension Employer": ("9247", "6211"), "NSITF": ("9108", "6209"), "Medical Allowance": ("9102", "6221")}
# Patch 0098: Industrial Training Fund levy, 1% of monthly pay, accrued each run (Brief 7.4A; Finance 22 Dec).
ITF_RATE = 0.01
ITF_ACCOUNTS = {"9248": ("ITF - Exp", "9200 - 9499 - Other Operating Expense", "Expense Account"),
                "6226": ("ITF - Payable", "6200 - Other Payables", "")}
PAYE_ACCOUNT = "6212"
TAX_STATES = ("Lagos", "Edo", "Delta", "Rivers", "Ogun", "Oyo", "Other")
OTHER = "Other"
COMPONENT_ACCOUNTS = {"13th Month": "9107", "Loan Repayment": "2605"}
PAYROLL_LIABILITIES = ("6207", "6209", "6210", "6211", "6212", "6221", "6222", "6223", "6226")
BRANCH_ALIAS = {"Oshodi": "Bolade", "Ebute": "Ebutte"}
HEAD_OFFICE = "Headquarters"
SALES_WORDS = ("sales", "marketing", "customer service")
HQ_DEPARTMENT_CC = {"finance": "70001", "account": "70001", "sales": "70002", "marketing": "70002",
                    "customer service": "70002", "purchase": "70003", "stores": "70003", "procurement": "70003",
                    "human resources": "70006", "hr ": "70006", "executive": "70011", "management": "70011",
                    "internal control": "70010", "legal": "70008", "fleet": "70014"}


def account(number, company):
    name = frappe.db.get_value("Account", {"account_number": number, "company": company, "is_group": 0}, "name")
    if not name:
        frappe.throw(_("Account {0} is missing in the chart of accounts.").format(number))
    return name


def _cc(prefix_code, hint=None):
    names = frappe.get_all("Cost Center", filters={"name": ["like", f"{prefix_code} - %"], "is_group": 0,
                                                    "disabled": 0}, pluck="name")
    if hint:
        names = sorted(names, key=lambda n: hint.lower() not in n.lower())
    return names[0] if names else None


def plant_prefix(branch):
    branch = BRANCH_ALIAS.get(branch, branch)
    cc = frappe.db.get_value("Warehouse", {"custom_sungas_branch": branch, "is_group": 0,
                                           "custom_default_cost_center": ["is", "set"]}, "custom_default_cost_center")
    return (cc or "")[:2] or None


def region_for(branch):
    if not branch or branch == HEAD_OFFICE:
        return None
    return frappe.db.get_value("Warehouse", {"custom_sungas_branch": BRANCH_ALIAS.get(branch, branch),
                                             "custom_sungas_region": ["is", "set"]}, "custom_sungas_region")


def target_cost_center(branch, department, current=None):
    """Plant staff: the plant's Sales (xx002) or Operations (xx004) centre. Head office: the department's 70xxx."""
    dept = (department or "").lower()
    if not branch or branch == HEAD_OFFICE:
        if current and current.startswith("7"):
            return current
        code = next((c for w, c in HQ_DEPARTMENT_CC.items() if w in dept), "70004")
        return _cc(code)
    prefix = plant_prefix(branch)
    if not prefix:
        return current
    func = "002" if any(w in dept for w in SALES_WORDS) else "004"
    return _cc(prefix + func, BRANCH_ALIAS.get(branch, branch)) or current


def cost_centre_changes():
    rows = []
    for e in frappe.get_all("Employee", filters={"status": "Active"}, limit_page_length=0,
                            fields=["name", "employee_name", "branch", "department", "payroll_cost_center"]):
        new = target_cost_center(e.branch, e.department, e.payroll_cost_center)
        if new and new != e.payroll_cost_center:
            rows.append(frappe._dict(e, new_cost_center=new))
    return rows


def align_cost_centres():
    """after_migrate: Employee.payroll_cost_center and the current Salary Structure Assignment follow the Branch."""
    for r in cost_centre_changes():
        frappe.db.set_value("Employee", r.name, "payroll_cost_center", r.new_cost_center, update_modified=False)
        ssa = frappe.db.get_value("Salary Structure Assignment", {"employee": r.name, "docstatus": 1}, "name",
                                  order_by="from_date desc")
        if ssa:
            frappe.db.delete("Employee Cost Center", {"parent": ssa, "parenttype": "Salary Structure Assignment"})
            frappe.get_doc({"doctype": "Employee Cost Center", "parent": ssa, "parenttype": "Salary Structure Assignment",
                            "parentfield": "payroll_cost_centers", "cost_center": r.new_cost_center,
                            "percentage": 100, "idx": 1}).db_insert()
        frappe.get_doc({"doctype": "Comment", "comment_type": "Info", "reference_doctype": "Employee",
                        "reference_name": r.name, "content": f"Patch 0097: payroll cost centre {r.payroll_cost_center or '-'}"
                        f" -> {r.new_cost_center} (Branch {r.branch})."}).insert(ignore_permissions=True)


def ensure_itf_accounts(company):
    abbr = frappe.get_cached_value("Company", company, "abbr")
    for no, (name, parent, acc_type) in ITF_ACCOUNTS.items():
        if frappe.db.get_value("Account", {"account_number": no, "company": company}):
            continue
        parent_name = f"{parent} - {abbr}"
        if not frappe.db.exists("Account", parent_name):
            continue
        frappe.get_doc({"doctype": "Account", "account_name": name, "account_number": no, "company": company,
                        "parent_account": parent_name, "account_type": acc_type, "is_group": 0}).insert(
            ignore_permissions=True)


def ensure_tax_state_dimension():
    """Patch 0098: 'Tax State' accounting dimension (Brief 7.4A: PAYE by state on the single account 6212)."""
    for st in TAX_STATES:
        if not frappe.db.exists("Sungas Tax State", st):
            frappe.get_doc({"doctype": "Sungas Tax State", "state_name": st}).insert(ignore_permissions=True)
    if not frappe.db.exists("Accounting Dimension", {"document_type": "Sungas Tax State"}):
        frappe.get_doc({"doctype": "Accounting Dimension", "document_type": "Sungas Tax State",
                        "label": "Tax State"}).insert(ignore_permissions=True)


def tax_state_field():
    return frappe.db.get_value("Accounting Dimension", {"document_type": "Sungas Tax State", "disabled": 0}, "fieldname")


def rollup_states(state_by_emp, minimum):
    """State with fewer than `minimum` staff in the run, or no state, becomes Other."""
    counts = defaultdict(int)
    for st in state_by_emp.values():
        counts[st] += 1
    return {e: (st if st and st in TAX_STATES and counts[st] >= minimum else OTHER) for e, st in state_by_emp.items()}


# Patch 0101: amounts HR enters each month as Additional Salary (overtime and the three deduction types).
VARIABLE_COMPONENTS = {
    "Overtime Allowance": ("Earning", "OT", "9101", 1),
    "Shortage Recovery": ("Deduction", "SHR", "2610", 0),
    "Disciplinary Fine": ("Deduction", "FINE", "7207", 0),
    "Unearned Pay Recovery": ("Deduction", "UPR", "9101", 0),
}
FINES_ACCOUNT = ("7207", "Staff Fines and Penalties", "7200 - Other Income")


def ensure_variable_components():
    for company in frappe.get_all("Company", pluck="name"):
        abbr = frappe.get_cached_value("Company", company, "abbr")
        no, name, parent = FINES_ACCOUNT
        if not frappe.db.get_value("Account", {"account_number": no, "company": company}) and frappe.db.exists(
                "Account", f"{parent} - {abbr}"):
            frappe.get_doc({"doctype": "Account", "account_name": name, "account_number": no, "company": company,
                            "parent_account": f"{parent} - {abbr}", "account_type": "Income Account",
                            "is_group": 0}).insert(ignore_permissions=True)
        for comp, (ctype, cabbr, acc_no, taxable) in VARIABLE_COMPONENTS.items():
            acc = frappe.db.get_value("Account", {"account_number": acc_no, "company": company, "is_group": 0}, "name")
            if frappe.db.exists("Salary Component", comp) or not acc:
                continue
            frappe.get_doc({"doctype": "Salary Component", "salary_component": comp, "salary_component_abbr": cabbr,
                            "type": ctype, "is_tax_applicable": taxable, "depends_on_payment_days": 0,
                            "description": "Patch 0101: entered by HR each month as Additional Salary.",
                            "accounts": [{"company": company, "account": acc}]}).insert(ignore_permissions=True)


def ensure_accounts():
    """after_migrate: payroll liability accounts carry no Account Type (ERPNext demands a party otherwise, and
    rejects a typed payroll payable account); 13th month -> 9107 Bonus, staff loans -> 2605 (brief 7.4A)."""
    for company in frappe.get_all("Company", pluck="name"):
        ensure_itf_accounts(company)
        for no in PAYROLL_LIABILITIES:
            name = frappe.db.get_value("Account", {"account_number": no, "company": company}, "name")
            if name and frappe.db.get_value("Account", name, "account_type") and not frappe.db.exists(
                    "GL Entry", {"account": name, "party": ["is", "set"]}):
                frappe.db.set_value("Account", name, "account_type", "", update_modified=False)
        for comp, no in COMPONENT_ACCOUNTS.items():
            acc = frappe.db.get_value("Account", {"account_number": no, "company": company, "is_group": 0}, "name")
            row = frappe.db.get_value("Salary Component Account", {"parent": comp, "company": company}, ["name", "account"],
                                      as_dict=True)
            if acc and row and row.account != acc:
                frappe.db.set_value("Salary Component Account", row.name, "account", acc, update_modified=False)


def employer_costs(slip, structure):
    """Statistical components are not stored on the slip; work them out with the slip's own formulas."""
    data, _default = slip.get_data_for_eval()
    out = {}
    for row in structure.get("earnings") + structure.get("deductions"):
        if row.statistical_component and row.salary_component in EMPLOYER_COSTS:
            out[row.salary_component] = flt(slip.eval_condition_and_formula(row, data), 2)
    return out


def build_rows(lines, company_cc, payable, reference, state_field="tax_state"):
    """lines: (account, cost_center, branch, region, tax_state, debit, credit[, employee]). Merges like lines,
    adds net pay. An employee is kept only on receivable lines (2610 shortage recovery clears that person)."""
    agg = defaultdict(lambda: [0.0, 0.0])
    for line in lines:
        acc, cc, br, rg, ts, dr, cr = line[:7]
        party = line[7] if len(line) > 7 else None
        agg[(acc, cc, br, rg, ts, party)][0] += flt(dr)
        agg[(acc, cc, br, rg, ts, party)][1] += flt(cr)
    rows = []
    for (acc, cc, br, rg, ts, party), (dr, cr) in sorted(agg.items(), key=lambda kv: tuple(str(x) for x in kv[0])):
        net = flt(dr - cr, 2)
        if net:
            row = {"account": acc, "cost_center": cc, "branch": br, "sungas_region": rg,
                   "debit_in_account_currency": max(net, 0), "credit_in_account_currency": max(-net, 0)}
            if ts and state_field:
                row[state_field] = ts
            if party:
                row.update(party_type="Employee", party=party)
            rows.append(row)
    net_pay = flt(sum(r["debit_in_account_currency"] - r["credit_in_account_currency"] for r in rows), 2)
    rows.append({"account": payable, "cost_center": company_cc, "credit_in_account_currency": net_pay,
                 "reference_type": reference[0], "reference_name": reference[1]})
    return rows, net_pay


def accrual_lines(pe, slips):
    """One set of ledger lines per slip; expense sides carry the plant, liability sides do not."""
    lines, comp_acc, structures = [], {}, {}

    def acc_of(comp):
        if comp not in comp_acc:
            comp_acc[comp] = frappe.db.get_value("Salary Component Account", {"parent": comp, "company": pe.company},
                                                 "account")
            if not comp_acc[comp]:
                frappe.throw(_("Salary Component {0} has no account for {1}.").format(comp, pe.company))
        return comp_acc[comp]

    docs = [frappe.get_doc("Salary Slip", n) for n in slips]
    minimum = frappe.db.get_single_value("Sungas Settings", "payroll_dimension_min_staff") or 5
    states = rollup_states({d.employee: frappe.get_cached_value("Employee", d.employee, "state_of_residence")
                            for d in docs}, minimum)
    itf_exp, itf_pay = account("9248", pe.company), account("6226", pe.company)
    for slip in docs:
        emp = frappe.get_cached_value("Employee", slip.employee, ["branch", "department", "payroll_cost_center"],
                                      as_dict=True)
        cc = target_cost_center(emp.branch, emp.department, emp.payroll_cost_center) or pe.cost_center
        br, rg = emp.branch, region_for(emp.branch)
        for e in slip.earnings:
            if not e.statistical_component and not e.do_not_include_in_total:
                lines.append((acc_of(e.salary_component), cc, br, rg, None, e.amount, 0))
        for d in slip.deductions:
            if not d.statistical_component and not d.do_not_include_in_total:
                acc = acc_of(d.salary_component)
                ts = states[slip.employee] if acc.startswith(PAYE_ACCOUNT) else None
                root, acc_type = frappe.get_cached_value("Account", acc, ["root_type", "account_type"])
                if root == "Expense":  # unearned pay recovered: reduces that plant's salary cost
                    lines.append((acc, cc, br, rg, None, 0, d.amount))
                elif acc_type == "Receivable":  # shortage recovery clears what that person owes
                    lines.append((acc, pe.cost_center, None, None, None, 0, d.amount, slip.employee))
                else:
                    lines.append((acc, pe.cost_center, None, None, ts, 0, d.amount))
        itf = flt(slip.gross_pay * ITF_RATE, 2)
        lines.append((itf_exp, cc, br, rg, None, itf, 0))
        lines.append((itf_pay, pe.cost_center, None, None, None, 0, itf))
        structure = structures.setdefault(slip.salary_structure, frappe.get_cached_doc("Salary Structure",
                                                                                         slip.salary_structure))
        for comp, amt in employer_costs(slip, structure).items():
            exp_no, pay_no = EMPLOYER_COSTS[comp]
            lines.append((account(exp_no, pe.company), cc, br, rg, None, amt, 0))
            lines.append((account(pay_no, pe.company), pe.cost_center, None, None, None, 0, amt))
    return lines

/**
 * Sungas customisation for Payroll Entry form.
 *
 * Adds a "Generate Bank Upload" button (only on submitted Payroll Entries)
 * that opens a dialog where finance can pick a bank, optionally tweak the
 * narration, and download the xlsx file directly -- no bench command needed.
 *
 * Server endpoint: sungas.payroll.bank_upload.generate_bank_upload
 */

const REVIEW_ROLES = ["Internal Control", "COO", "HR Manager", "HR User", "LPG Head of Finance",
                      "Accounts Manager", "System Manager"];
const BANK_UPLOAD_ROLES = ["LPG Head of Finance", "Accounts Manager", "System Manager"];

const SUPPORTED_BANKS = [
    { value: "stanbic", label: "Stanbic IBTC" },
    { value: "fidelity", label: "Fidelity Bank" },
];

frappe.ui.form.on("Payroll Entry", {
    refresh: function (frm) {
        // Patch 0112: System Manager clears a TEST payroll (journals, slips and the payroll) so it can be rerun.
        if (!frm.is_new() && frappe.user.has_role("System Manager")) {
            frm.add_custom_button(__("Clear Test Payroll"), () => {
                frappe.prompt({ fieldname: "confirm", fieldtype: "Data", reqd: 1,
                    label: __("Type {0} to confirm", [frm.doc.name]),
                    description: __("Cancels and deletes this payroll's bank entry, payroll journal and all salary slips, then the payroll itself. This cannot be undone. Additional Salary, salary assignments and employee records are kept.") },
                (v) => frappe.call({ method: "sungas.payroll.clear_test.clear_test_payroll",
                    args: { payroll_entry: frm.doc.name, confirm: v.confirm }, freeze: true })
                    .then((r) => r.message && frappe.msgprint(r.message)),
                __("Clear test payroll {0}?", [frm.doc.name]), __("Clear"));
            }, __("Test"));
        }
        // Patch 0100: say plainly whether every qualifying staff member is on this payroll.
        if (!frm.is_new() && (frm.doc.employees || []).length) {
            frappe.call({ method: "sungas.overrides.payroll_entry.employee_coverage", args: { payroll_entry: frm.doc.name },
                callback: (r) => {
                    const c = r.message; if (!c) return;
                    const period = `${frappe.datetime.str_to_user(frm.doc.start_date)} - ${frappe.datetime.str_to_user(frm.doc.end_date)}`;
                    if (c.missing.length) {
                        frm.dashboard.add_comment(__("{0} staff on this payroll, but {1} active staff with a salary structure for {2} are NOT on it: {3}. Click Get Employees.",
                            [c.on_list, c.missing.length, period, c.missing.join(", ")]), "red", true);
                    } else {
                        frm.dashboard.add_comment(__("All {0} qualifying staff for {1} are on this payroll (active, salary structure in place, not left before the period).",
                            [c.on_list, period]), "green", true);
                    }
                    if (c.left.length) frm.dashboard.add_comment(__("{0} staff left before this period but are still marked Active, so they are correctly left off: {1}. HR should set them to Left.",
                        [c.left.length, c.left.join(", ")]), "orange", true);
                    if (c.no_structure.length) frm.dashboard.add_comment(__("{0} active staff have no salary structure and are paid outside this payroll (e.g. vigilantes, interns, freelancers).",
                        [c.no_structure.length]), "blue", true);
                } });
        }
        // Patch 0080: red banner when staff in this run share a mobile, NIN, BVN or bank account.
        if (!frm.is_new() && (frm.doc.employees || []).length) {
            frappe.call({
                method: "sungas.payroll.duplicate_check.check",
                args: { payroll_entry: frm.doc.name },
                callback: (r) => {
                    const n = (r.message || []).length;
                    if (n) frm.dashboard.set_headline_alert(
                        __("{0} possible duplicate staff in this payroll (shared mobile, NIN, BVN or bank account) -- see the comment below before approving.", [n]),
                        "red");
                },
            });
        }
        if (frm.is_new() || frm.doc.docstatus === 2) return;
        // Patch 0091: the approval workflow hides HRMS's own "Create Salary Slips" (it submits the entry).
        // HR creates the draft slips here, so the accuracy check and the approvers have slips to review.
        if (frm.doc.docstatus === 0 && (frm.doc.employees || []).length && !frm.doc.salary_slips_created
            && ["Draft", "Rejected", undefined, null, ""].includes(frm.doc.workflow_state)
            && (frappe.user.has_role("HR Manager") || frappe.user.has_role("HR User"))) {
            frm.add_custom_button(__("Create Salary Slips"), () => {
                frm.call({ doc: frm.doc, method: "create_salary_slips", freeze: true,
                           freeze_message: __("Creating salary slips...") })
                    .then(() => {
                        frappe.show_alert({ message: __("Salary slips are being created. Refresh in a minute, then Run Accuracy Check."), indicator: "blue" });
                        frm.reload_doc();
                    });
            }).addClass("btn-primary");
        }
        // Patch 0095: one-click rebuild of this payroll's draft slips after a fix (Draft / Rejected only).
        const editable = ["Draft", "Rejected", undefined, null, ""].includes(frm.doc.workflow_state);
        if (frm.doc.docstatus === 0 && frm.doc.salary_slips_created && editable
            && (frappe.user.has_role("HR Manager") || frappe.user.has_role("HR User"))) {
            frm.add_custom_button(__("Rebuild Salary Slips"), () => {
                frappe.confirm(__("Delete this payroll's draft salary slips and make them again with the current salary rules?"), () => {
                    frappe.call({ method: "sungas.overrides.payroll_entry.rebuild_slips", args: { payroll_entry: frm.doc.name },
                                  freeze: true, freeze_message: __("Rebuilding salary slips...") })
                        .then((r) => {
                            frappe.show_alert({ message: __("{0} slips deleted and being made again. Refresh in a minute, then Run Accuracy Check.", [r.message]), indicator: "blue" });
                            frm.reload_doc();
                        });
                });
            }, __("Review"));
        }
        // Outside Draft / Rejected the employee list must not change.
        if (frm.doc.docstatus === 0 && !editable) frm.remove_custom_button(__("Get Employees"));
        // Patch 0092: review spreadsheet -- one row per slip, every earning / deduction, last month and flags.
        if (frm.doc.salary_slips_created && REVIEW_ROLES.some((r) => frappe.user.has_role(r))) {
            frm.add_custom_button(__("Download Review Sheet"), () => {
                frappe.call({ method: "sungas.payroll.review_sheet.generate", args: { payroll_entry: frm.doc.name },
                              freeze: true, freeze_message: __("Building the review sheet...") })
                    .then((r) => { if (r.message) window.open(r.message.file_url, "_blank"); });
            }, __("Review"));
        }
        // Patch 0091: bank upload only once the COO has approved, and only for Finance.
        if (frm.doc.docstatus === 1 && BANK_UPLOAD_ROLES.some((r) => frappe.user.has_role(r))) {
            frm.add_custom_button(__("Generate Bank Upload"), function () {
                show_bank_upload_dialog(frm);
            }, __("Bank Upload"));
            // Patch 0103: staff with Salary Mode = Cash are left off the bank file; Finance pays them from this list.
            frm.add_custom_button(__("Cash Pay List"), () => {
                frappe.call({ method: "sungas.payroll.bank_upload.generate_cash_pay_list", args: { payroll_entry: frm.doc.name },
                              freeze: true })
                    .then((r) => { if (r.message) { window.open(r.message.file_url, "_blank");
                        frappe.show_alert({ message: __("{0} staff, total {1}", [r.message.row_count, format_currency(r.message.total, "NGN")]), indicator: "green" }); } });
            }, __("Bank Upload"));
            // Patch 0107: PAYE per state tax office and pension per PFA.
            [["PAYE Schedule", "generate_paye_schedule"], ["Pension Schedule", "generate_pension_schedule"]].forEach(([label, fn]) => {
                frm.add_custom_button(__(label), () => {
                    frappe.call({ method: `sungas.payroll.statutory_schedules.${fn}`, args: { payroll_entry: frm.doc.name }, freeze: true })
                        .then((r) => { if (!r.message) return; window.open(r.message.file_url, "_blank");
                            const m = r.message;
                            frappe.show_alert({ message: __("{0} staff, total {1}", [m.row_count, format_currency(m.total, "NGN")]), indicator: "green" });
                            if (m.missing || m.no_pfa) frappe.msgprint(__("{0} staff are missing a {1}{2}. See the Missing details sheet; HR should complete them on the Employee record.",
                                [m.missing, fn.includes("paye") ? "TIN" : "RSA PIN", m.no_pfa ? __(" and {0} have no PFA", [m.no_pfa]) : ""])); });
                }, __("Statutory"));
            });
        }
    },
});

function show_bank_upload_dialog(frm) {
    // Pre-compute a default narration like "PAYMENT OF MAY 2026 SALARY"
    let default_narration = "";
    if (frm.doc.start_date) {
        const d = frappe.datetime.str_to_obj(frm.doc.start_date);
        const months = ["JANUARY","FEBRUARY","MARCH","APRIL","MAY","JUNE",
                        "JULY","AUGUST","SEPTEMBER","OCTOBER","NOVEMBER","DECEMBER"];
        default_narration = `PAYMENT OF ${months[d.getMonth()]} ${d.getFullYear()} SALARY`;
    }

    const dialog = new frappe.ui.Dialog({
        title: __("Generate Bank Upload"),
        fields: [
            {
                fieldname: "bank",
                fieldtype: "Select",
                label: __("Bank"),
                options: SUPPORTED_BANKS.map(b => `${b.value}\n`).join("").trim() ||
                         SUPPORTED_BANKS.map(b => b.value).join("\n"),
                reqd: 1,
                default: "stanbic",
                description: __("Pick the bank you'll upload to. Each bank has its own column layout."),
            },
            {
                fieldname: "narration",
                fieldtype: "Data",
                label: __("Narration"),
                default: default_narration,
                description: __("Goes on each beneficiary's narration line. Fidelity clamps to 5-47 chars."),
            },
            {
                fieldname: "include_draft",
                fieldtype: "Check",
                label: __("Include Draft Slips (Dry Run)"),
                default: frm.doc.docstatus === 1 ? 0 : 1,
                description: __("Tick this if the Payroll Entry hasn't been fully submitted yet and you want to preview the file."),
            },
        ],
        primary_action_label: __("Generate"),
        primary_action: function (values) {
            frappe.dom.freeze(__("Building xlsx..."));
            frappe.call({
                method: "sungas.payroll.bank_upload.generate_bank_upload",
                args: {
                    payroll_entry: frm.doc.name,
                    bank: values.bank,
                    narration: values.narration || "",
                    include_draft: values.include_draft ? 1 : 0,
                },
                callback: function (r) {
                    frappe.dom.unfreeze();
                    if (!r.message) return;
                    dialog.hide();
                    frappe.show_alert({
                        message: __("Generated {0} ({1} rows). Downloading...",
                                    [r.message.file_name, r.message.row_count]),
                        indicator: "green",
                    }, 7);
                    // Open in new tab (private file => browser will download)
                    window.open(r.message.file_url, "_blank");
                    // Refresh the form so the new attachment shows up.
                    frm.reload_doc();
                },
                error: function () {
                    frappe.dom.unfreeze();
                },
            });
        },
    });

    dialog.show();
}

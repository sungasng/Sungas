const M = "sungas.sungas.doctype.sungas_reconciliation_case.sungas_reconciliation_case.";
frappe.ui.form.on("Sungas Reconciliation Case", {
  refresh(frm) {
    const d = frm.doc, call = (m, a) => frappe.call(M + m, { name: d.name, ...(a || {}) }).then(() => frm.reload_doc());
    if (["Cleared", "Written off"].includes(d.status) || frm.is_new()) return;
    if (d.status === "Open") frm.add_custom_button(__("I'm on it"), () => call("take"));
    if (["Open", "Investigating"].includes(d.status))
      frm.add_custom_button(__("Put up for approval"), () => {
        frappe.prompt([
          { fieldname: "resolution", fieldtype: "Select", label: __("Resolution"), reqd: 1,
            options: "Explained: timing\nBank or provider corrected it\nPosting error corrected in ERPNext\nWrite off" },
          { fieldname: "note", fieldtype: "Small Text", label: __("What you found"), reqd: 1 },
        ], (v) => call("propose", v), __("Put up for approval"));
      });
    if (d.status === "Awaiting approval" && d.resolved_by !== frappe.session.user) {
      frm.add_custom_button(__("Approve"), () => call("approve")).addClass("btn-primary");
      frm.add_custom_button(__("Send back"), () =>
        frappe.prompt({ fieldname: "reason", fieldtype: "Small Text", label: __("Why"), reqd: 1 }, (v) => call("send_back", v)));
    }
  },
});

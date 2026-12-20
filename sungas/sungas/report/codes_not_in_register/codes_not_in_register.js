// Patch 0084 -- Unknown Codes: put a code into the Payment Channel register with its plant
frappe.query_reports["Codes Not in Register"] = {
  filters: [],
  get_datatable_options(options) { return Object.assign(options, { checkboxColumn: true }); },
  onload(report) {
    report.page.add_inner_button(__("Add to register"), () => {
      const row = (frappe.query_report.get_checked_items() || [])[0];
      if (!row) return frappe.msgprint(__("Tick one row first."));
      if (row.kind === "Merchant ID") return frappe.msgprint(__("Merchant numbers are recorded on the provider, not the register."));
      frappe.prompt([
        { fieldname: "code", fieldtype: "Data", label: __("Code"), default: row.code, read_only: 1 },
        { fieldname: "kind", fieldtype: "Data", label: __("Kind"), default: row.kind, read_only: 1 },
        { fieldname: "plant", fieldtype: "Link", options: "Warehouse", label: __("Plant"), reqd: 1 },
        { fieldname: "provider", fieldtype: "Link", options: "Sungas Payment Provider", label: __("Provider") },
        { fieldname: "pos_profile", fieldtype: "Link", options: "POS Profile", label: __("Till (terminals only)") },
      ], (v) => frappe.call("sungas.recon_api.add_to_register", v).then(() => {
        frappe.show_alert({ message: __("{0} added to the register", [v.code]), indicator: "green" });
        report.refresh();
      }), __("Add {0} to the register", [row.code]));
    });
  },
};

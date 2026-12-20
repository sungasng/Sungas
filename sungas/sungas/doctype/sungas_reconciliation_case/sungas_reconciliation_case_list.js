frappe.listview_settings["Sungas Reconciliation Case"] = {
  get_indicator(d) {
    return { Open: [__("Open"), "red"], Investigating: [__("Investigating"), "orange"],
      "Awaiting approval": [__("Awaiting approval"), "blue"], Cleared: [__("Cleared"), "green"],
      "Written off": [__("Written off"), "gray"] }[d.status];
  },
  onload(list) {
    list.page.add_inner_button(__("Run matching now"), () =>
      frappe.prompt([
        { fieldname: "from_date", fieldtype: "Date", label: __("From"), reqd: 1, default: frappe.datetime.add_days(frappe.datetime.get_today(), -10) },
        { fieldname: "to_date", fieldtype: "Date", label: __("To"), reqd: 1, default: frappe.datetime.add_days(frappe.datetime.get_today(), -1) },
      ], (v) => frappe.call({ method: "sungas.recon_api.run_now", args: v, freeze: true, freeze_message: __("Matching…") })
        .then((r) => {
          const x = r.message || {};
          const notes = Object.entries(x.notes || {}).map(([k, n]) => `<li>${k} (${n})</li>`).join("");
          frappe.msgprint(__("Checked {0} item(s): {1} new case(s), {2} cleared.", [x.checked, x.opened, x.cleared]) +
            (notes ? `<ul>${notes}</ul>` : ""));
          list.refresh();
        }), __("Run matching now")));
  },
};

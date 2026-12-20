// Patch 0085 -- reconciliation dashboard
frappe.query_reports["Reconciliation Daily"] = {
  filters: [{ fieldname: "date", label: __("Credits up to"), fieldtype: "Date", default: frappe.datetime.add_days(frappe.datetime.get_today(), -1) }],
  onload(report) {
    report.page.add_inner_button(__("Open cases"), () => frappe.set_route("List", "Sungas Reconciliation Case", { status: ["in", ["Open", "Investigating", "Awaiting approval"]] }));
    report.page.add_inner_button(__("Send Monday pack now"), () =>
      frappe.call("sungas.recon_pack.send_pack_now").then((r) => frappe.show_alert({ message: __("Sent to {0} people", [r.message]), indicator: "green" })));
  },
};

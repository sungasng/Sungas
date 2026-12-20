// Patch 0087a -- Plant Manager day-close scorecard
frappe.query_reports["Plant Day Close Scorecard"] = {
  filters: [{ fieldname: "month", label: __("Month (any date in it)"), fieldtype: "Date", default: frappe.datetime.get_today() }],
  onload(report) {
    report.page.add_inner_button(__("Plant Day Closes"), () => frappe.set_route("List", "Sungas Plant Day Close"));
  },
};

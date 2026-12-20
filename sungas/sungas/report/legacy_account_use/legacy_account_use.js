// Patch 0085 -- legacy / shared account use by payer
frappe.query_reports["Legacy Account Use"] = {
  filters: [
    { fieldname: "from_date", label: __("From"), fieldtype: "Date", default: frappe.datetime.add_days(frappe.datetime.get_today(), -7), reqd: 1 },
    { fieldname: "to_date", label: __("To"), fieldtype: "Date", default: frappe.datetime.add_days(frappe.datetime.get_today(), -1), reqd: 1 },
  ],
};

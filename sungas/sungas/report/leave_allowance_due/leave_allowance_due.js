frappe.query_reports["Leave Allowance Due"] = {
	filters: [
		{ fieldname: "month", label: __("Month"), fieldtype: "Date", reqd: 1,
		  default: frappe.datetime.add_months(frappe.datetime.month_start(), 1),
		  description: __("Any date in the month") },
	],
};

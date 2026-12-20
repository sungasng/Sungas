// Patch 0083 -- R1 card match
frappe.query_reports["Card Sales vs Provider"] = {
  filters: [
    { fieldname: "from_date", label: __("From"), fieldtype: "Date", default: frappe.datetime.add_days(frappe.datetime.get_today(), -7), reqd: 1 },
    { fieldname: "to_date", label: __("To"), fieldtype: "Date", default: frappe.datetime.add_days(frappe.datetime.get_today(), -1), reqd: 1 },
    { fieldname: "plant", label: __("Plant"), fieldtype: "Link", options: "Warehouse" },
    { fieldname: "only_differences", label: __("Only differences"), fieldtype: "Check", default: 0 },
  ],
  formatter(value, row, column, data, default_formatter) {
    value = default_formatter(value, row, column, data);
    if (column.fieldname === "status" && data && data.status !== "Matched") value = `<span style="color:#c0392b">${value}</span>`;
    return value;
  },
};

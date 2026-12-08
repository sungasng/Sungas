// Patch 0043 / 0073 -- cash handover: the Plant Manager counts the cash a till, rider or field officer hands over
// and confirms what he received; a Bank Deposit then banks one or more handovers.
frappe.ui.form.on("Sungas Cash Lodgement", {
	refresh(frm) {
		const d = frm.doc;
		if (d.docstatus === 0 && !d.__islocal) {
			frm.dashboard.set_headline(__("Count the cash handed over, enter what you received, then Submit."));
		}
		if (d.status === "With Plant Manager") {
			frm.dashboard.set_headline(__("Received {0}. Bank it with a Bank Deposit (one deposit can cover several handovers).",
				[format_currency(d.lodged_amount)]));
			frm.add_custom_button(__("Bank Deposit"), () =>
				frappe.new_doc("Sungas Bank Deposit", { plant: d.plant, company: d.company }), __("Create"));
		}
		if (d.bank_deposit) {
			frm.add_custom_button(__("Open bank deposit"), () => frappe.set_route("Form", "Sungas Bank Deposit", d.bank_deposit));
		}
		if (d.status === "In Transit" && d.bank_journal) {
			frm.add_custom_button(__("Open draft bank posting"), () => frappe.set_route("Form", "Journal Entry", d.bank_journal));
		}
	},
	lodged_amount(frm) {
		frm.set_value("difference", flt(frm.doc.lodged_amount) - flt(frm.doc.cash_to_lodge));
	},
});

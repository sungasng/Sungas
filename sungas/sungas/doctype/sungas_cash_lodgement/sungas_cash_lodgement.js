// Patch 0043 -- Plant Manager records the bank deposit; Finance matches the draft bank posting.
frappe.ui.form.on("Sungas Cash Lodgement", {
	setup(frm) {
		frm.set_query("bank_account", () => ({
			filters: { company: frm.doc.company, account_type: "Bank", is_group: 0 },
		}));
	},
	refresh(frm) {
		if (frm.doc.status === "In Transit" && frm.doc.bank_journal) {
			frm.dashboard.set_headline(
				__("Finance: match {0} to the bank statement, then submit the draft bank posting {1}.", [
					format_currency(frm.doc.lodged_amount), frm.doc.bank_journal,
				]),
			);
			frm.add_custom_button(__("Open draft bank posting"), () =>
				frappe.set_route("Form", "Journal Entry", frm.doc.bank_journal));
			const finance = ["LPG Head of Finance", "Accounts Manager", "Accounts User"].some((r) => frappe.user.has_role(r))
				&& !frappe.user.has_role("LPG Plant Manager");
			if (finance) {
				frm.add_custom_button(__("Reject slip"), () =>
					frappe.prompt([{ fieldname: "reason", fieldtype: "Small Text", label: __("What is wrong with the slip"), reqd: 1 }],
						(v) => frappe.call({ method: "sungas.shift_controls.reject_slip", args: { name: frm.doc.name, reason: v.reason },
							callback: () => frm.reload_doc() }), __("Reject the deposit slip")));
			}
		}
		if (frm.doc.status === "Slip Rejected") {
			frm.dashboard.set_headline(__("Finance rejected the slip: {0}. Attach a clearer photo by {1}.",
				[frappe.utils.escape_html(frm.doc.slip_rejected_reason || ""), frappe.datetime.str_to_user(frm.doc.slip_resubmit_by)]));
			frm.add_custom_button(__("Attach new slip"), () =>
				frappe.prompt([{ fieldname: "slip", fieldtype: "Attach Image", label: __("Photo of deposit slip"), reqd: 1 }],
					(v) => frappe.call({ method: "sungas.shift_controls.resubmit_slip", args: { name: frm.doc.name, deposit_slip: v.slip },
						callback: () => frm.reload_doc() }), __("Attach a clearer slip"))).addClass("btn-primary");
		}
	},
	lodged_amount(frm) {
		frm.set_value("difference", flt(frm.doc.lodged_amount) - flt(frm.doc.cash_to_lodge));
	},
});

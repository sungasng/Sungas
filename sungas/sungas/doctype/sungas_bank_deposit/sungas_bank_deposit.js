// Patch 0073 -- the Plant Manager banks the cash he holds; Finance matches the draft bank posting.
frappe.ui.form.on("Sungas Bank Deposit", {
	setup(frm) {
		frm.set_query("bank_account", () => ({ filters: { company: frm.doc.company, account_type: "Bank", is_group: 0 } }));
		frm.set_query("handover", "handovers", () => ({
			filters: { plant: frm.doc.plant, docstatus: 1, status: "With Plant Manager" },
		}));
	},
	refresh(frm) {
		const d = frm.doc;
		if (d.docstatus === 0) {
			frm.add_custom_button(__("Get cash not yet banked"), () => {
				if (!d.plant) return frappe.msgprint(__("Choose the plant first."));
				frappe.call({ method: "sungas.bank_deposit.pending_handovers", args: { plant: d.plant } }).then((r) => {
					frm.clear_table("handovers");
					(r.message || []).forEach((x) => Object.assign(frm.add_child("handovers"), x));
					frm.refresh_field("handovers");
					frm.trigger("totals");
					if (!(r.message || []).length) frappe.msgprint(__("No confirmed cash handovers waiting to be banked at {0}.", [d.plant]));
				});
			}).addClass("btn-primary");
		}
		if (d.status === "In Transit" && d.bank_journal) {
			frm.dashboard.set_headline(__("Finance: match {0} to the bank statement, then submit the draft bank posting {1}.",
				[format_currency(d.amount_banked), d.bank_journal]));
			frm.add_custom_button(__("Open draft bank posting"), () => frappe.set_route("Form", "Journal Entry", d.bank_journal));
			const finance = ["LPG Head of Finance", "Accounts Manager", "Accounts User"].some((r) => frappe.user.has_role(r))
				&& !frappe.user.has_role("LPG Plant Manager");
			if (finance) {
				frm.add_custom_button(__("Reject slip"), () =>
					frappe.prompt([{ fieldname: "reason", fieldtype: "Small Text", label: __("What is wrong with the slip"), reqd: 1 }],
						(v) => frappe.call({ method: "sungas.bank_deposit.reject_slip", args: { name: d.name, reason: v.reason },
							callback: () => frm.reload_doc() }), __("Reject the deposit slip")));
			}
		}
		if (d.status === "Slip Rejected") {
			frm.dashboard.set_headline(__("Finance rejected the slip: {0}. Attach a clearer photo by {1}.",
				[frappe.utils.escape_html(d.slip_rejected_reason || ""), frappe.datetime.str_to_user(d.slip_resubmit_by)]));
			frm.add_custom_button(__("Attach new slip"), () =>
				frappe.prompt([{ fieldname: "slip", fieldtype: "Attach Image", label: __("Photo of deposit slip"), reqd: 1 }],
					(v) => frappe.call({ method: "sungas.bank_deposit.resubmit_slip", args: { name: d.name, deposit_slip: v.slip },
						callback: () => frm.reload_doc() }), __("Attach a clearer slip"))).addClass("btn-primary");
		}
	},
	amount_banked(frm) {
		frm.trigger("totals");
	},
	totals(frm) {
		const total = flt(frm.doc.carried_in) + (frm.doc.handovers || []).reduce((a, r) => a + flt(r.amount), 0);
		frm.set_value("total_held", total);
		frm.set_value("held_back", Math.max(total - flt(frm.doc.amount_banked), 0));
	},
});

frappe.ui.form.on("Sungas Bank Deposit Handover", {
	handovers_remove(frm) {
		frm.trigger("totals");
	},
});

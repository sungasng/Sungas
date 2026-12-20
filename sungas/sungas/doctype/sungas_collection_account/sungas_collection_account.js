frappe.ui.form.on("Sungas Collection Account", {
  refresh(frm) {
    if (frm.is_new()) return;
    if (frm.doc.check_note && !frm.doc.confirmed) frm.dashboard.set_headline_alert(frm.doc.check_note, "orange");
    if (!frm.doc.confirmed) {
      frm.add_custom_button(__("Confirm account"), () =>
        frappe.confirm(__("Confirm bank, account number, name and plants are correct?"), () =>
          frappe.call("sungas.sungas.doctype.sungas_collection_account.sungas_collection_account.confirm",
            { name: frm.doc.name }).then(() => frm.reload_doc())));
    }
  },
});

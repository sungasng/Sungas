frappe.ui.form.on("Sungas Statement Import", {
  refresh(frm) {
    if (frm.is_new() || frm.doc.status === "Queued") {
      if (frm.doc.status === "Queued") setTimeout(() => frm.reload_doc(), 5000);
      return;
    }
    frm.add_custom_button(frm.doc.status === "Draft" ? __("Import") : __("Import again"), () =>
      frappe.call("sungas.sungas.doctype.sungas_statement_import.sungas_statement_import.start", { name: frm.doc.name })
        .then(() => frm.reload_doc()));
    if (frm.doc.status === "Imported") {
      const dt = frm.doc.import_type === "Bank statement" ? "Sungas Bank Event" : "Sungas Provider Transaction";
      frm.add_custom_button(__("View lines"), () => frappe.set_route("List", dt, { import_ref: frm.doc.name }));
    }
  },
});

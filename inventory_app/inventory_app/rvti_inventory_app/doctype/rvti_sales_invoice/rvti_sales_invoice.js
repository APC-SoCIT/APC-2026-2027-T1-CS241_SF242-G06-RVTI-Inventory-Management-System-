frappe.ui.form.on("RVTI Sales Invoice", {
    refresh(frm) {
        if (frm.is_new()) return;

        if (frm.doc.status === "Draft") {
            frm.add_custom_button("Issue Invoice", () => {
                frm.set_value("status", "Issued");
                frm.save();
            }, "Workflow");
        }
        if (frm.doc.status === "Issued") {
            frm.add_custom_button("Print Invoice", () => frm.print_doc());
        }
        if (["Draft", "Issued"].includes(frm.doc.status)) {
            frm.add_custom_button("Cancel Invoice", () => {
                frm.set_value("status", "Cancelled");
                frm.save();
            }, "Workflow");
        }
    },
});

frappe.ui.form.on("RVTI Sales Invoice Item", {
    item(frm, cdt, cdn) {
        const row = locals[cdt][cdn];
        if (!row.item) return;
        frappe.call({
            method: "inventory_app.auth.check_stock_availability",
            args: { item: row.item, qty: row.qty || 1 },
            callback(r) {
                if (r.message && !r.message.enough) {
                    frappe.show_alert({
                        message: `Only ${r.message.available} in stock for ${row.item}`,
                        indicator: "orange",
                    });
                }
            },
        });
    },
    qty(frm, cdt, cdn) { update_amount(frm, cdt, cdn); },
    rate(frm, cdt, cdn) { update_amount(frm, cdt, cdn); },
});

function update_amount(frm, cdt, cdn) {
    const row = locals[cdt][cdn];
    frappe.model.set_value(cdt, cdn, "amount", (row.qty || 0) * (row.rate || 0));
    let total = 0;
    (frm.doc.items || []).forEach(r => { total += (r.qty || 0) * (r.rate || 0); });
    frm.set_value("total_amount", total);
}

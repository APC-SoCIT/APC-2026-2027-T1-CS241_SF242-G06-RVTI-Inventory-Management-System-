frappe.ui.form.on("RVTI Goods Received Note", {
    purchase_order(frm) {
        if (!frm.doc.purchase_order) return;
        frappe.call({
            method: "inventory_app.rvti_inventory_app.doctype.rvti_goods_received_note.rvti_goods_received_note.get_po_items",
            args: { purchase_order: frm.doc.purchase_order },
            callback(r) {
                frm.clear_table("items");
                (r.message || []).forEach(row => frm.add_child("items", row));
                frm.refresh_field("items");
            },
        });
    },

    refresh(frm) {
        if (frm.is_new()) return;

        const move = (label, status) => {
            frm.add_custom_button(label, () => {
                frm.set_value("status", status);
                frm.save();
            }, "Workflow");
        };

        if (frm.doc.status === "Draft") move("Send for Sign-off", "Pending Sign-off");
        if (frm.doc.status === "Pending Sign-off") {
            move("Acknowledge (Sign-off)", "Acknowledged");
            move("Reject Delivery", "Rejected");
            move("Return to Draft", "Draft");
        }

        if (frm.doc.has_discrepancy && frm.doc.status !== "Acknowledged") {
            frm.dashboard.set_headline_alert(
                "Discrepancy found: " + (frm.doc.discrepancy_summary || ""), "red"
            );
        }
    },
});

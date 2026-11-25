frappe.ui.form.on("RVTI Purchase Order", {
    refresh(frm) {
        if (frm.is_new()) return;

        const move = (label, status) => {
            frm.add_custom_button(label, () => {
                frm.set_value("status", status);
                frm.save();
            }, "Workflow");
        };

        if (frm.doc.status === "Draft") move("Submit for Approval", "Pending Approval");
        if (frm.doc.status === "Pending Approval") {
            move("Issue to Supplier", "Issued");
            move("Return to Draft", "Draft");
            frm.add_custom_button("Reject Order", () => {
                frappe.prompt(
                    { fieldname: "reason", fieldtype: "Small Text", label: "Rejection Reason", reqd: 1 },
                    values => {
                        frm.set_value("rejection_reason", values.reason);
                        frm.set_value("status", "Rejected");
                        frm.save();
                    },
                    "Reject Purchase Order"
                );
            }, "Workflow");
        }

        if (frm.doc.status === "Issued") {
            frm.add_custom_button("Create GRN", () => {
                frappe.new_doc("RVTI Goods Received Note", { purchase_order: frm.doc.name });
            });
        }
    },
});

frappe.ui.form.on("RVTI Purchase Order Item", {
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

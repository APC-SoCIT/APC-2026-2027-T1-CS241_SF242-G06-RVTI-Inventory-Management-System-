frappe.ui.form.on("RVTI GRN", {
	setup(frm) {
		frm.set_query("purchase_order", () => ({ filters: { status: "Issued" } }));
	},

	purchase_order(frm) {
		if (!frm.doc.purchase_order || !frm.is_new()) return;
		frappe.call({
			method: "inventory_app.rvti_inventory_app.doctype.rvti_grn.rvti_grn.get_po_items",
			args: { purchase_order: frm.doc.purchase_order },
		}).then((r) => {
			frm.clear_table("items");
			(r.message.items || []).forEach((row) => frm.add_child("items", row));
			frm.set_value("supplier", r.message.supplier);
			frm.refresh_field("items");
			if (!(r.message.items || []).length) {
				frappe.msgprint(__("Everything on this purchase order has already been received."));
			}
		});
	},

	refresh(frm) {
		if (frm.doc.has_mismatch && frm.doc.mismatch_summary) {
			frm.dashboard.add_comment(
				"<b>" + __("Mismatch flagged") + "</b><br>" + frappe.utils.escape_html(frm.doc.mismatch_summary).replace(/\n/g, "<br>"),
				"orange", true
			);
		}
		if (frm.is_new() || frm.is_dirty()) return;

		frm.page.set_indicator(frm.doc.status, {
			"Draft": "gray", "Pending Acknowledgment": "orange", "Acknowledged": "green", "Cancelled": "red",
		}[frm.doc.status]);

		const run = (method, args) =>
			frm.call({ doc: frm.doc, method: method, args: args || {}, freeze: true }).then(() => frm.reload_doc());
		const is_head = frappe.user.has_role(["RVTI Purchasing", "RVTI Admin", "System Manager"]);
		if (!is_head) return;

		if (frm.doc.status === "Draft") {
			frm.add_custom_button(__("Submit for Acknowledgment"), () => run("submit_for_acknowledgment")).addClass("btn-primary");
		}
		if (frm.doc.status === "Pending Acknowledgment") {
			frm.add_custom_button(__("Acknowledge GRN"), () => {
				if (!frm.doc.has_mismatch) {
					frappe.confirm(__("Acknowledge this GRN and add the accepted quantities to stock?"), () => run("acknowledge"));
					return;
				}
				frappe.prompt([
					{ fieldname: "summary", fieldtype: "HTML", options: "<div class='text-danger'>" +
						frappe.utils.escape_html(frm.doc.mismatch_summary).replace(/\n/g, "<br>") + "</div>" },
					{ fieldname: "resolution", fieldtype: "Select", label: "Decision", reqd: 1,
						options: "\nConfirmed as Delivered\nResolved with Supplier", default: frm.doc.resolution || "" },
					{ fieldname: "resolution_notes", fieldtype: "Small Text", label: "Notes", reqd: 1, default: frm.doc.resolution_notes || "" },
				], (v) => run("acknowledge", v), __("Resolve Mismatch and Acknowledge"), __("Acknowledge"));
			}).addClass("btn-primary");
		}
		if (["Draft", "Pending Acknowledgment"].includes(frm.doc.status)) {
			frm.add_custom_button(__("Cancel GRN"), () => {
				frappe.confirm(__("Cancel this GRN? Nothing has been added to stock."), () => run("cancel_grn"));
			}, __("Actions"));
		}
	},
});

frappe.ui.form.on("RVTI GRN Item", {
	received_qty: update_accepted,
	rejected_qty: update_accepted,
});

function update_accepted(frm, cdt, cdn) {
	const row = locals[cdt][cdn];
	frappe.model.set_value(cdt, cdn, "accepted_qty", (row.received_qty || 0) - (row.rejected_qty || 0));
}

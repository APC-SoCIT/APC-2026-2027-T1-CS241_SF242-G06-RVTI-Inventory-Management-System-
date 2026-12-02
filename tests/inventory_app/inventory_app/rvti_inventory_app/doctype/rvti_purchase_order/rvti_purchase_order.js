frappe.ui.form.on("RVTI Purchase Order", {
	refresh(frm) {
		if (frm.is_new() || frm.is_dirty()) return;

		const is_head = frappe.user.has_role(["RVTI Purchasing", "RVTI Admin", "System Manager"]);
		const run = (method, args) =>
			frm.call({ doc: frm.doc, method: method, args: args || {}, freeze: true }).then(() => frm.reload_doc());

		frm.page.set_indicator(frm.doc.status, {
			"Draft": "gray", "Pending Approval": "orange", "Issued": "blue", "Completed": "green", "Rejected": "red",
		}[frm.doc.status]);

		if (!is_head) return;

		if (frm.doc.status === "Draft") {
			frm.add_custom_button(__("Submit for Approval"), () => run("submit_for_approval")).addClass("btn-primary");
		}
		if (frm.doc.status === "Pending Approval") {
			frm.add_custom_button(__("Approve"), () => run("approve"), __("Actions"));
			frm.add_custom_button(__("Reject"), () => {
				frappe.prompt(
					{ fieldname: "reason", fieldtype: "Small Text", label: "Reason for rejection", reqd: 1 },
					(v) => run("reject", { reason: v.reason }),
					__("Reject Purchase Order")
				);
			}, __("Actions"));
		}
		if (frm.doc.status === "Issued") {
			frm.add_custom_button(__("Create GRN"), () => {
				frappe.new_doc("RVTI GRN", { purchase_order: frm.doc.name });
			}).addClass("btn-primary");
			frm.add_custom_button(__("Close Order"), () => {
				frappe.confirm(__("Mark this order as Completed even if some items are still outstanding?"), () => run("mark_completed"));
			}, __("Actions"));
		}
		if (frm.doc.status === "Rejected") {
			frm.add_custom_button(__("Reopen as Draft"), () => run("reopen"));
		}
	},
});

frappe.ui.form.on("RVTI Purchase Order Item", {
	qty: update_row,
	unit_price: update_row,
	items_remove(frm) { update_totals(frm); },
});

function update_row(frm, cdt, cdn) {
	const row = locals[cdt][cdn];
	frappe.model.set_value(cdt, cdn, "amount", (row.qty || 0) * (row.unit_price || 0));
	update_totals(frm);
}

function update_totals(frm) {
	let qty = 0, amount = 0;
	(frm.doc.items || []).forEach((r) => { qty += r.qty || 0; amount += (r.qty || 0) * (r.unit_price || 0); });
	frm.set_value("total_qty", qty);
	frm.set_value("total_amount", amount);
}

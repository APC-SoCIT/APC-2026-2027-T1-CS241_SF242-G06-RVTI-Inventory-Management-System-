frappe.ui.form.on("RVTI Sales Invoice", {
	refresh(frm) {
		if (frm.is_new() || frm.is_dirty()) return;

		frm.page.set_indicator(frm.doc.status, { "Draft": "gray", "Issued": "green", "Cancelled": "red" }[frm.doc.status]);

		const run = (method, args) =>
			frm.call({ doc: frm.doc, method: method, args: args || {}, freeze: true }).then(() => frm.reload_doc());
		const can_issue = frappe.user.has_role(["RVTI Sales", "RVTI Accounting", "RVTI Admin", "System Manager"]);
		const can_cancel = frappe.user.has_role(["RVTI Accounting", "RVTI Admin", "System Manager"]);

		if (frm.doc.status === "Draft" && can_issue) {
			frm.add_custom_button(__("Issue Invoice"), () => {
				frappe.confirm(__("Issue this invoice? Stock will be deducted."), () => run("issue_invoice"));
			}).addClass("btn-primary");
		}
		if (frm.doc.status === "Issued") {
			frm.add_custom_button(__("Print Invoice"), () => frm.print_doc()).addClass("btn-primary");
			if (can_cancel) {
				frm.add_custom_button(__("Cancel Invoice"), () => {
					frappe.prompt(
						{ fieldname: "reason", fieldtype: "Small Text", label: "Reason for cancelling", reqd: 1 },
						(v) => run("cancel_invoice", { reason: v.reason }),
						__("Cancel Invoice"), __("Cancel Invoice")
					);
				}, __("Actions"));
			}
		}
	},
});

frappe.ui.form.on("RVTI Sales Invoice Item", {
	item(frm, cdt, cdn) {
		const row = locals[cdt][cdn];
		if (!row.item) return;
		frappe.call({
			method: "inventory_app.rvti_inventory_app.doctype.rvti_sales_invoice.rvti_sales_invoice.get_stock",
			args: { item: row.item },
		}).then((r) => frappe.model.set_value(cdt, cdn, "available_stock", r.message));
	},
	qty(frm, cdt, cdn) {
		const row = locals[cdt][cdn];
		if (row.available_stock !== undefined && row.qty > row.available_stock) {
			frappe.show_alert({ message: __("Only {0} in stock for {1}", [row.available_stock, row.item]), indicator: "red" });
		}
		update_row(frm, cdt, cdn);
	},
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

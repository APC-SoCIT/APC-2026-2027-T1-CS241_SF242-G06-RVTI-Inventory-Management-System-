// Copyright (c) 2026, Reise Verkaufe Traders, Incorporated (RVTI)
// rvti_item.js — Desk Form Controller for RVTI Item (UC-03 & PAS 2 Valuation)

frappe.ui.form.on("RVTI Item", {
	refresh(frm) {
		frm.trigger("render_alerts");
		frm.trigger("recompute_pas2_valuation");

		// Quick navigation to stock entries for this item
		if (!frm.is_new()) {
			frm.add_custom_button(__("View Stock Movements"), () => {
				frappe.set_route("List", "RVTI Stock Entry", { item: frm.doc.item_code });
			}, __("Actions"));
		}
	},

	render_alerts(frm) {
		frm.dashboard.clear_headline();

		// 1. Reorder Level Alert (UC-04 Trigger)
		const stock = flt(frm.doc.current_stock);
		const reorder = flt(frm.doc.reorder_level);
		if (stock <= reorder && reorder > 0) {
			frm.dashboard.set_headline_alert(
				__("⚠️ <b>Reorder Warning:</b> Current stock ({0} {1}) is at or below the reorder threshold ({2} {1}). Ready for purchase requisition (UC-04).", [
					stock,
					frm.doc.unit || "units",
					reorder
				]),
				"orange"
			);
		}

		// 2. PAS 2 Impairment Alert (LCNRV)
		if (cint(frm.doc.is_impaired)) {
			frm.dashboard.set_headline_alert(
				__("📉 <b>PAS 2 Impairment Loss:</b> Cost (₱{0}) exceeds Net Realizable Value (₱{1}). Write-down of ₱{2} recognized; carrying amount is ₱{3}.", [
					format_currency(frm.doc.moving_avg_cost || frm.doc.standard_cost),
					format_currency(frm.doc.nrv),
					format_currency(frm.doc.write_down_amount),
					format_currency(frm.doc.carrying_amount)
				]),
				"red"
			);
		}
	},

	unit_price(frm) {
		frm.trigger("recompute_pas2_valuation");
	},

	estimated_selling_cost(frm) {
		frm.trigger("recompute_pas2_valuation");
	},

	standard_cost(frm) {
		frm.trigger("recompute_pas2_valuation");
	},

	moving_avg_cost(frm) {
		frm.trigger("recompute_pas2_valuation");
	},

	current_stock(frm) {
		frm.trigger("recompute_pas2_valuation");
		frm.trigger("render_alerts");
	},

	reorder_level(frm) {
		frm.trigger("render_alerts");
	},

	recompute_pas2_valuation(frm) {
		const price = flt(frm.doc.unit_price);
		const estSelling = flt(frm.doc.estimated_selling_cost);
		const stock = flt(frm.doc.current_stock);

		// PAS 2: NRV = Estimated Selling Price - Estimated Costs of Completion & Disposal
		const nrv = Math.max(0, price - estSelling);
		frm.set_value("nrv", nrv);

		// Cost basis: moving_avg_cost preferred, else standard_cost
		const cost = flt(frm.doc.moving_avg_cost) || flt(frm.doc.standard_cost) || 0.0;

		// LCNRV: min(Cost, NRV)
		const lcnrvUnit = Math.min(cost, nrv);
		frm.set_value("lcnrv_unit_value", lcnrvUnit);

		const isImpaired = cost > nrv && stock > 0 ? 1 : 0;
		frm.set_value("is_impaired", isImpaired);

		const writeDown = isImpaired ? (cost - nrv) * stock : 0.0;
		frm.set_value("write_down_amount", Math.round(writeDown * 100) / 100);

		const carrying = stock * lcnrvUnit;
		frm.set_value("carrying_amount", Math.round(carrying * 100) / 100);

		const totalVal = stock * cost;
		frm.set_value("total_inventory_value", Math.round(totalVal * 100) / 100);
	},

	validate(frm) {
		// Category check
		const validCategories = ["Aggregates", "Fluids", "Synthetics", "Other"];
		if (frm.doc.category && !validCategories.includes(frm.doc.category)) {
			frappe.msgprint({
				title: __("Invalid Category"),
				indicator: "red",
				message: __("Category '{0}' is not supported. Please select Aggregates, Fluids, or Synthetics.", [frm.doc.category])
			});
			frappe.validated = false;
		}

		if (flt(frm.doc.unit_price) < 0) {
			frappe.msgprint({
				title: __("Invalid Price"),
				indicator: "red",
				message: __("Selling Price cannot be negative.")
			});
			frappe.validated = false;
		}

		if (flt(frm.doc.standard_cost) < 0) {
			frappe.msgprint({
				title: __("Invalid Cost"),
				indicator: "red",
				message: __("Standard Cost cannot be negative.")
			});
			frappe.validated = false;
		}
	}
});

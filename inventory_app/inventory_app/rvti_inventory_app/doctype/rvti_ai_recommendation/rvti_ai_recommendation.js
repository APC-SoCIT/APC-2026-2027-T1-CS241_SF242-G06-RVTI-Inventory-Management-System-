frappe.ui.form.on("RVTI AI Recommendation", {
	refresh(frm) {
		// ── "Generate AI Suggestions" button ──
		if (frm.doc.status === "Draft" && frm.doc.project_type) {
			frm.add_custom_button(
				__("✨ Generate AI Suggestions"),
				function () {
					frappe.call({
						method: "inventory_app.ai.material_recommender.suggest_materials",
						args: {
							recommendation_id: frm.doc.name,
						},
						freeze: true,
						freeze_message: __("AI is analyzing your project requirements..."),
						callback: function (r) {
							if (r.message && r.message.status === "success") {
								frm.reload_doc();
								frappe.show_alert({
									message: __(
										"AI generated {0} material suggestions.",
										[r.message.total_items]
									),
									indicator: "green",
								});
							}
						},
					});
				},
				__("AI Actions")
			);
		}

		// ── "Approve & Execute" button ──
		if (frm.doc.status === "Pending Review" && frm.doc.items && frm.doc.items.length > 0) {
			frm.add_custom_button(
				__("✅ Approve & Execute"),
				function () {
					frappe.confirm(
						__(
							"This will approve {0} material lines and create the corresponding stock entries. Continue?",
							[frm.doc.items.length]
						),
						function () {
							frappe.call({
								method: "inventory_app.ai.hitl_controller.approve_recommendation",
								args: {
									recommendation_id: frm.doc.name,
									reviewer_remarks: frm.doc.review_remarks || "",
								},
								freeze: true,
								freeze_message: __("Processing approval..."),
								callback: function (r) {
									if (r.message && r.message.status === "success") {
										frm.reload_doc();
										frappe.show_alert({
											message: __("Recommendation approved and executed."),
											indicator: "green",
										});
									}
								},
							});
						}
					);
				},
				__("AI Actions")
			);

			// ── "Reject" button ──
			frm.add_custom_button(
				__("❌ Reject"),
				function () {
					let d = new frappe.ui.Dialog({
						title: __("Reject Recommendation"),
						fields: [
							{
								fieldname: "reason",
								fieldtype: "Small Text",
								label: __("Reason for Rejection"),
								reqd: 1,
							},
						],
						primary_action_label: __("Reject"),
						primary_action(values) {
							frappe.call({
								method: "inventory_app.ai.hitl_controller.reject_recommendation",
								args: {
									recommendation_id: frm.doc.name,
									reason: values.reason,
								},
								callback: function (r) {
									if (r.message && r.message.status === "success") {
										d.hide();
										frm.reload_doc();
										frappe.show_alert({
											message: __("Recommendation rejected."),
											indicator: "red",
										});
									}
								},
							});
						},
					});
					d.show();
				},
				__("AI Actions")
			);
		}

		// ── Visual indicators ──
		if (frm.doc.duplicate_po_warning) {
			frm.dashboard.set_headline(
				__('<span style="color:orange">⚠️ Duplicate PO Warning: Similar items were recently ordered. Review the AI Metadata section.</span>')
			);
		}

		if (frm.doc.items_shortage > 0) {
			frm.dashboard.add_comment(
				__("{0} items have stock shortages and may require new purchase orders.", [
					frm.doc.items_shortage,
				]),
				"yellow",
				true
			);
		}
	},
});


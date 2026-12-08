// The Role list in Frappe Desk starts with Frappe's own built-in roles (about 30).
// RVTI only uses its four official roles, so show only those by default.
// Frappe's roles are still there (Frappe needs them), and "Show Frappe roles" brings them back.
frappe.listview_settings["Role"] = {
	filters: [["is_custom", "=", 1]],
	onload(listview) {
		listview.page.add_inner_button(__("Show Frappe roles"), () => {
			listview.filter_area.clear().then(() => listview.refresh());
		});
		listview.page.add_inner_button(__("Show RVTI roles only"), () => {
			listview.filter_area.clear().then(() => {
				listview.filter_area.add([["Role", "is_custom", "=", 1]]);
			});
		});
	},
};

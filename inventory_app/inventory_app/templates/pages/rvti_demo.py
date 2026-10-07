import frappe

def get_context(context):
	frappe.local.flags.redirect_location = "/assets/inventory_app/rvti/index.html"
	raise frappe.Redirect

import frappe


def get_context(context):
    # Redirect guests to custom login page
    if frappe.session.user == "Guest":
        frappe.local.flags.redirect_location = "/rvti-login"
        raise frappe.Redirect

    user = frappe.session.user
    roles = frappe.get_roles(user)
    is_admin = (user == "Administrator" or "System Manager" in roles or "Head of Purchasing" in roles)

    context.is_admin = 1 if is_admin else 0
    context.current_user = user
    csrf = ""
    try:
        from frappe.sessions import get_csrf_token
        csrf = get_csrf_token()
    except Exception:
        try:
            csrf = frappe.session.data.csrf_token or ""
        except Exception:
            pass
    context.csrf_token = csrf
    context.no_cache = 1
    context.show_sidebar = False


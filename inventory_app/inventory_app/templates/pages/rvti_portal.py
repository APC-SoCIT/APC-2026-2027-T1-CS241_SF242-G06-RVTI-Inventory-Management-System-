import frappe


def get_context(context):
    if frappe.session.user == "Guest":
        frappe.local.flags.redirect_location = "/rvti-login"
        raise frappe.Redirect

    user = frappe.session.user
    roles = [r for r in frappe.get_roles(user) if r not in ("All", "Guest")]
    is_admin = (user == "Administrator" or "System Manager" in roles or "RVTI Admin" in roles)

    user_doc = frappe.db.get_value(
        "User", user, ["full_name", "first_name"], as_dict=True
    ) or {}
    full_name = user_doc.get("full_name") or user_doc.get("first_name") or user
    parts = [p for p in str(full_name).strip().split() if p]
    initials = "".join(p[0].upper() for p in parts[:2]) or "RV"

    primary_role = "ADMIN" if is_admin else (roles[0].upper() if roles else "UNASSIGNED")

    csrf = ""
    try:
        from frappe.sessions import get_csrf_token
        csrf = get_csrf_token()
        frappe.db.commit()
    except Exception:
        try:
            csrf = frappe.session.data.csrf_token or ""
        except Exception:
            pass

    context.current_user = user
    context.user_fullname = full_name
    context.user_initials = initials
    context.user_roles = roles
    context.primary_role = primary_role
    context.is_admin = 1 if is_admin else 0
    context.csrf_token = csrf
    context.no_cache = 1
    context.show_sidebar = False
    return context

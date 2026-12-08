import frappe
from inventory_app.auth import (
    ROLE_PURCHASING,
    get_allowed_tabs_for_user,
    rvti_roles_only,
)


def get_context(context):
    if frappe.session.user == "Guest":
        frappe.local.flags.redirect_location = "/rvti-login"
        raise frappe.Redirect

    user = frappe.session.user
    raw_roles = frappe.get_roles(user)
    rvti_roles = rvti_roles_only(raw_roles)
    is_admin = (user == "Administrator" or "System Manager" in raw_roles or ROLE_PURCHASING in raw_roles)

    user_doc = frappe.db.get_value(
        "User", user, ["full_name", "first_name"], as_dict=True
    ) or {}
    full_name = user_doc.get("full_name") or user_doc.get("first_name") or user
    parts = [p for p in str(full_name).strip().split() if p]
    initials = "".join(p[0].upper() for p in parts[:2]) or "RV"

    if is_admin and ROLE_PURCHASING not in rvti_roles:
        rvti_roles = [ROLE_PURCHASING] + rvti_roles

    primary_role = (
        ROLE_PURCHASING
        if is_admin
        else (rvti_roles[0] if rvti_roles else "Unassigned")
    )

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
    context.user_roles = rvti_roles
    context.primary_role = primary_role
    context.is_admin = 1 if is_admin else 0
    context.allowed_tabs = get_allowed_tabs_for_user(user)
    context.csrf_token = csrf
    context.no_cache = 1
    context.show_sidebar = False
    return context

import frappe


def get_context(context):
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

    context.csrf_token = csrf
    context.no_cache = 1
    context.show_sidebar = False
    return context

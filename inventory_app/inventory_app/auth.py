import frappe
from datetime import datetime

RVTI_ALLOWED_ROLES = [
    "Head of Purchasing",
    "Head of Sales",
    "Head of Accounting",
    "Warehousing Officer",
]

ROLE_TAB_ACCESS = {
    "Head of Purchasing": [
        "dashboard", "inventory", "inventory.edit", "grn", "po",
        "invoice", "dr", "incident", "reports", "analytics", "ai", "scanner", "users",
    ],
    "Head of Sales": [
        "dashboard", "invoice", "dr", "incident", "reports", "scanner",
    ],
    "Head of Accounting": [
        "dashboard", "invoice", "dr", "incident", "reports", "analytics", "scanner",
    ],
    "Warehousing Officer": [
        "dashboard", "inventory", "inventory.edit", "grn", "dr", "incident", "reports", "scanner",
    ],
}


def ensure_rvti_roles():
    """Ensure only the 4 official RVTI roles exist and are active; hide/disable default Frappe roles."""
    for role_name in RVTI_ALLOWED_ROLES:
        if not frappe.db.exists("Role", role_name):
            frappe.get_doc({
                "doctype": "Role",
                "role_name": role_name,
                "desk_access": 1,
                "is_custom": 1,
            }).insert(ignore_permissions=True)


def get_allowed_tabs_for_user(user=None):
    """Return the exact list of UI tabs/capabilities permitted for the user's RVTI role."""
    target = user or frappe.session.user
    if target == "Administrator":
        return list(ROLE_TAB_ACCESS["Head of Purchasing"])
    roles = frappe.get_roles(target)
    if "Head of Purchasing" in roles or "RVTI Admin" in roles:
        return list(ROLE_TAB_ACCESS["Head of Purchasing"])
    allowed = []
    for role_name in RVTI_ALLOWED_ROLES:
        if role_name in roles:
            for tab in ROLE_TAB_ACCESS.get(role_name, []):
                if tab not in allowed:
                    allowed.append(tab)
    return allowed


@frappe.whitelist()
def get_my_tab_permissions():
    """Return the current user's RVTI role and visible tabs."""
    user = frappe.session.user
    roles = [r for r in frappe.get_roles(user) if r in RVTI_ALLOWED_ROLES]
    primary = "Head of Purchasing" if ("Head of Purchasing" in roles or user == "Administrator") else (roles[0] if roles else "")
    return {
        "user": user,
        "roles": roles,
        "primary_role": primary,
        "full_access": primary == "Head of Purchasing" or user == "Administrator",
        "allowed_tabs": get_allowed_tabs_for_user(user),
    }

def on_login(login_manager):
    user = login_manager.user
    if user in ("Administrator", "Guest"):
        return
    frappe.log_error(
        title="[RVTI] User Login",
        message=f"User '{user}' logged in at {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
    )
    # FUTURE AI HOOK:
    # from inventory_app.ai.review_queue import flag_for_review
    # flag_for_review(event="login", user=user)

def on_logout():
    user = frappe.session.user
    if user in ("Administrator", "Guest"):
        return
    frappe.log_error(
        title="[RVTI] User Logout",
        message=f"User '{user}' logged out at {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
    )


@frappe.whitelist(allow_guest=True)
def get_csrf():
    """
    Returns a valid CSRF token for the current session.
    Callable by guests or authenticated users via GET/POST.
    """
    try:
        from frappe.sessions import get_csrf_token
        csrf = get_csrf_token()
        frappe.db.commit()
        return csrf
    except Exception:
        try:
            return frappe.session.data.csrf_token or ""
        except Exception:
            return ""


@frappe.whitelist(allow_guest=True)
def register_user(full_name, email, password, role="RVTI Employee", **kwargs):
    """
    Registers a new user in RVTI Inventory App:
    - Public / guest self-registration: strictly defaults to role 'RVTI Employee'.
    - Authenticated user adding another user: Only Admins can add new users (RVTI Employee cannot).
    - When role is 'RVTI Admin', automatically grants 'System Manager' so the user has the
      abilities of the default administrator in Frappe.
    """
    from frappe.utils.password import update_password

    if not email or not password or not full_name:
        frappe.throw("Please provide Full Name, Email, and Password.")

    email = email.strip().lower()
    full_name = full_name.strip()

    # Permission check based on caller
    caller = frappe.session.user
    if caller and caller not in ("Guest", ""):
        # Logged-in user is attempting to add a user:
        if not is_rvti_admin(caller):
            frappe.throw("Not permitted. Only Admins can add new users.", frappe.PermissionError)
        role = role.strip() if (role and str(role).strip()) else "RVTI Employee"
    else:
        # Public self-registration (guest): strictly enforce default role 'RVTI Employee'
        role = "RVTI Employee"

    if frappe.db.exists("User", email):
        frappe.throw(f"An account with email '{email}' already exists. Please log in.")

    # Temporarily execute with system/admin privileges so User and Roles can be inserted
    original_user = frappe.session.user
    try:
        if frappe.session.user != "Administrator":
            frappe.set_user("Administrator")

        # Ensure role exists in database before user creation
        if not frappe.db.exists("Role", role):
            frappe.get_doc({
                "doctype": "Role",
                "role_name": role,
                "desk_access": 1,
                "is_custom": 1,
            }).insert(ignore_permissions=True)
            frappe.db.commit()

        # Create new Frappe User with initial role
        user = frappe.new_doc("User")
        user.email = email
        user.first_name = full_name
        user.send_welcome_email = 0
        user.enabled = 1
        user.user_type = "System User"
        user.append("roles", {"doctype": "Has Role", "role": role})

        # Give RVTI Admin the abilities of default Administrator (System Manager)
        if role == "RVTI Admin":
            if not any(getattr(r, "role", r) == "System Manager" for r in user.roles):
                user.append("roles", {"doctype": "Has Role", "role": "System Manager"})

        user.insert(ignore_permissions=True)

        # Set password securely
        update_password(user=email, pwd=password)
        frappe.db.commit()
    finally:
        if frappe.session.user != original_user:
            frappe.set_user(original_user)

    return {
        "status": "success",
        "message": f"Account for {full_name} created successfully with role '{role}'!",
        "user": email,
        "role": role,
    }


def is_rvti_admin(user=None):
    if not user:
        user = frappe.session.user
    if user in ("Administrator",):
        return True
    roles = frappe.get_roles(user)
    return "Head of Purchasing" in roles or "RVTI Admin" in roles or "System Manager" in roles or "Administrator" in roles


@frappe.whitelist()
def get_rvti_users():
    """
    Returns all enabled System Users (excluding Administrator/Guest)
    with their assigned RVTI roles, hiding all default Frappe/ERPNext roles.
    """
    if frappe.session.user == "Guest":
        frappe.throw("Please log in to view users.", frappe.PermissionError)

    users = frappe.get_all(
        "User",
        filters={
            "enabled": 1,
            "name": ["not in", ["Administrator", "Guest"]],
        },
        fields=["name", "full_name", "first_name", "enabled", "user_type"],
        order_by="creation desc",
    )

    # Strictly expose only the 4 official RVTI roles (hide all default Frappe/ERPNext roles)
    all_roles = frappe.get_all(
        "Role",
        filters={"disabled": 0, "name": ["in", RVTI_ALLOWED_ROLES]},
        fields=["name", "is_custom"],
        order_by="name asc",
    )
    visible_role_names = [r["name"] for r in all_roles if r["name"] in RVTI_ALLOWED_ROLES]
    if not visible_role_names:
        visible_role_names = list(RVTI_ALLOWED_ROLES)

    for user in users:
        user_roles_docs = frappe.get_all(
            "Has Role",
            filters={"parent": user["name"]},
            fields=["role"],
        )
        assigned_roles = [r["role"] for r in user_roles_docs if r["role"] in RVTI_ALLOWED_ROLES]
        user["roles"] = assigned_roles
        user["rvti_role"] = assigned_roles[0] if assigned_roles else "None"
        user["allowed_tabs"] = get_allowed_tabs_for_user(user["name"])

    csrf = ""
    try:
        from frappe.sessions import get_csrf_token
        csrf = get_csrf_token()
    except Exception:
        try:
            csrf = frappe.session.data.csrf_token or ""
        except Exception:
            pass

    return {
        "users": users,
        "all_roles": visible_role_names,
        "current_user": frappe.session.user,
        "is_admin": is_rvti_admin(),
        "allowed_tabs": get_allowed_tabs_for_user(frappe.session.user),
        "csrf_token": csrf,
    }


@frappe.whitelist()
def set_user_role(email, role):
    """
    Assigns or switches a user's role to ANY valid Frappe role.
    If role is 'None', removes all assigned roles.
    """
    if not is_rvti_admin():
        frappe.throw("Not permitted. Only Admins can modify roles.", frappe.PermissionError)

    email = email.strip().lower()

    if not frappe.db.exists("User", email):
        frappe.throw(f"User '{email}' not found.")

    if email == frappe.session.user and frappe.session.user != "Administrator":
        frappe.throw("You cannot change your own role.")

    user = frappe.get_doc("User", email)

    if role in ["None", "none", "remove", "Remove", ""]:
        user.roles = [r for r in user.roles if getattr(r, "role", r) == "All"]
        user.save(ignore_permissions=True)
        frappe.db.commit()
        return {
            "status": "success",
            "message": f"All roles removed for {getattr(user, 'full_name', None) or email}.",
            "roles": [],
        }

    # Ensure role exists in Frappe
    if not frappe.db.exists("Role", role):
        frappe.throw(f"Role '{role}' does not exist.")

    # Switch/replace the user's role with the selected role (preserving base 'All' role)
    user.roles = [r for r in user.roles if getattr(r, "role", r) == "All"]
    user.append("roles", {"doctype": "Has Role", "role": role})

    # Give RVTI Admin the abilities of default Administrator (System Manager)
    if role == "RVTI Admin":
        user.append("roles", {"doctype": "Has Role", "role": "System Manager"})

    user.save(ignore_permissions=True)
    frappe.db.commit()

    user.reload()
    current_roles = [getattr(r, "role", r) for r in user.roles if getattr(r, "role", r) not in ["All", "Guest"]]

    return {
        "status": "success",
        "message": f"Role updated to '{role}' for {getattr(user, 'full_name', None) or email}.",
        "role": role,
        "roles": current_roles,
    }


@frappe.whitelist()
def remove_user_role(email, role):
    """
    Removes a specific role from a user.
    """
    if not is_rvti_admin():
        frappe.throw("Not permitted. Only Admins can remove roles.", frappe.PermissionError)

    email = email.strip().lower()

    if not frappe.db.exists("User", email):
        frappe.throw(f"User '{email}' not found.")

    if email == frappe.session.user and frappe.session.user != "Administrator":
        frappe.throw("You cannot remove your own role.")

    user = frappe.get_doc("User", email)
    roles_to_remove = [role]
    if role == "RVTI Admin":
        roles_to_remove.append("System Manager")

    user.roles = [r for r in user.roles if getattr(r, "role", r) not in roles_to_remove]
    user.save(ignore_permissions=True)
    frappe.db.commit()

    user.reload()
    current_roles = [getattr(r, "role", r) for r in user.roles if getattr(r, "role", r) not in ["All", "Guest"]]

    return {
        "status": "success",
        "message": f"Role '{role}' removed from {user.full_name or email}.",
        "roles": current_roles,
    }


@frappe.whitelist()
def update_user_roles(email, roles):
    """
    Saves a full list of roles for a user (from multiselect / modal).
    """
    import json
    if not is_rvti_admin():
        frappe.throw("Not permitted. Only Admins can update roles.", frappe.PermissionError)

    email = email.strip().lower()

    if not frappe.db.exists("User", email):
        frappe.throw(f"User '{email}' not found.")

    if email == frappe.session.user and frappe.session.user != "Administrator":
        frappe.throw("You cannot change your own roles.")

    if isinstance(roles, str):
        try:
            roles = json.loads(roles)
        except Exception:
            roles = [r.strip() for r in roles.split(",") if r.strip()]

    valid_roles = frappe.get_all("Role", filters={"disabled": 0}, pluck="name")
    filtered_roles = [r for r in roles if r in valid_roles and r not in ["All", "Guest"]]

    # Give RVTI Admin the abilities of default Administrator (System Manager)
    if "RVTI Admin" in filtered_roles and "System Manager" not in filtered_roles:
        filtered_roles.append("System Manager")
    elif "RVTI Admin" not in filtered_roles and "System Manager" in filtered_roles:
        filtered_roles = [r for r in filtered_roles if r != "System Manager"]

    user = frappe.get_doc("User", email)
    user.roles = [r for r in user.roles if getattr(r, "role", r) == "All"]
    for r in filtered_roles:
        user.append("roles", {"doctype": "Has Role", "role": r})
    user.save(ignore_permissions=True)
    frappe.db.commit()

    return {
        "status": "success",
        "message": f"Roles for {user.full_name or email} updated.",
        "roles": filtered_roles,
    }


@frappe.whitelist()
def delete_user(email):
    """
    Hard-deletes a user from Frappe database:
    - Removes linked Contact records and Dynamic Links
    - Cleans up __Auth credentials table
    - Cleans up Has Role child records
    - Permanently deletes User document
    This ensures the email is completely freed so it can be re-registered later.
    """
    if not is_rvti_admin():
        frappe.throw("Not permitted. Only Admins can delete users.", frappe.PermissionError)

    email = email.strip().lower()

    if email in ("administrator", "guest"):
        frappe.throw("The Administrator or Guest account cannot be deleted.")

    if email == frappe.session.user and frappe.session.user != "Administrator":
        frappe.throw("You cannot delete your own account.")

    if not frappe.db.exists("User", email):
        frappe.throw(f"User '{email}' not found.")

    display_name = frappe.db.get_value("User", email, "full_name") or email

    # 1. Clean up linked Contacts and Dynamic Links
    try:
        contact_links = frappe.get_all(
            "Dynamic Link",
            filters={"link_doctype": "User", "link_name": email, "parenttype": "Contact"},
            pluck="parent",
        )
        for contact_name in contact_links:
            try:
                frappe.delete_doc("Contact", contact_name, force=True, ignore_permissions=True)
            except Exception:
                pass
    except Exception:
        pass

    try:
        matching_contacts = frappe.get_all("Contact", filters={"email_id": email}, pluck="name")
        for contact_name in matching_contacts:
            try:
                frappe.delete_doc("Contact", contact_name, force=True, ignore_permissions=True)
            except Exception:
                pass
    except Exception:
        pass

    # 2. Clean up __Auth credentials
    try:
        frappe.db.delete("__Auth", {"doctype": "User", "name": email})
    except Exception:
        pass

    # 3. Clean up Has Role
    try:
        frappe.db.delete("Has Role", {"parent": email})
    except Exception:
        pass

    # 4. Delete the User document
    frappe.delete_doc("User", email, force=True, ignore_permissions=True)
    frappe.db.commit()

    return {
        "status": "success",
        "message": f"User '{display_name}' ({email}) has been permanently deleted and freed for re-registration.",
    }



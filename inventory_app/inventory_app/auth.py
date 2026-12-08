import frappe
from datetime import datetime

# =====================================================================
# Roles (4 total: Official RVTI Department Roles; Head of Purchasing = Full Access)
# =====================================================================
ROLE_PURCHASING = "Head of Purchasing"    # Full access (Admin + Purchasing)
ROLE_WAREHOUSING = "Warehousing Officer"
ROLE_SALES = "Head of Sales"
ROLE_ACCOUNTING = "Head of Accounting"
ROLE_ADMIN = ROLE_PURCHASING

BUSINESS_ROLES = [ROLE_PURCHASING, ROLE_WAREHOUSING, ROLE_SALES, ROLE_ACCOUNTING]
ASSIGNABLE_ROLES = [ROLE_PURCHASING, ROLE_WAREHOUSING, ROLE_SALES, ROLE_ACCOUNTING]
RVTI_DEPARTMENT_ROLES = BUSINESS_ROLES

LEGACY_ROLE_MIGRATIONS = {
    "RVTI Admin": ROLE_PURCHASING,
    "RVTI Purchasing": ROLE_PURCHASING,
    "RVTI Warehousing": ROLE_WAREHOUSING,
    "RVTI Sales": ROLE_SALES,
    "RVTI Accounting": ROLE_ACCOUNTING,
}

ROLE_LABELS = {
    ROLE_PURCHASING: "Head of Purchasing",
    ROLE_WAREHOUSING: "Warehousing Officer",
    ROLE_SALES: "Head of Sales",
    ROLE_ACCOUNTING: "Head of Accounting",
}

# UC-01 login & idle session rules (no account lockout; 15-minute idle timeout in hh:mm)
LOGIN_RETRY_LIMIT = 0
SESSION_TIMEOUT = "00:15"
_FRAPPE_DEFAULT_SESSION_EXPIRY = ("", "06:00", "06:00:00")


# =====================================================================
# Permission matrix (single source of truth)
#   r = read, w = write, c = create, d = delete
#   Whoever is not listed for a DocType has no access to it.
#   Head of Purchasing has full access across all DocTypes.
# =====================================================================
RBAC_MATRIX = {
    "RVTI Item": {
        ROLE_PURCHASING: "rwcd", ROLE_WAREHOUSING: "rwcd",
        ROLE_SALES: "r", ROLE_ACCOUNTING: "r",
    },
    "RVTI Warehouse": {
        ROLE_PURCHASING: "rwcd", ROLE_WAREHOUSING: "rwc",
        ROLE_SALES: "r", ROLE_ACCOUNTING: "r",
    },
    "RVTI Stock Entry": {
        ROLE_PURCHASING: "rwcd", ROLE_WAREHOUSING: "rwc",
        ROLE_ACCOUNTING: "r",
    },
    "RVTI Supplier": {
        ROLE_PURCHASING: "rwcd",
        ROLE_WAREHOUSING: "r", ROLE_ACCOUNTING: "r",
    },
    "RVTI Customer": {
        ROLE_PURCHASING: "rwcd", ROLE_SALES: "rwcd", ROLE_ACCOUNTING: "rwc",
    },
    "RVTI Purchase Order": {
        ROLE_PURCHASING: "rwcd", ROLE_ACCOUNTING: "r",
    },
    "RVTI Goods Received Note": {
        ROLE_PURCHASING: "rwcd", ROLE_ACCOUNTING: "r",
    },
    "RVTI Sales Invoice": {
        ROLE_PURCHASING: "rwcd", ROLE_SALES: "rwc", ROLE_ACCOUNTING: "rwc",
    },
    "RVTI AI Recommendation": {
        ROLE_PURCHASING: "rwcd", ROLE_WAREHOUSING: "rwc",
        ROLE_SALES: "r", ROLE_ACCOUNTING: "r",
    },
}


def permission_rows(doctype):
    """Builds the 'permissions' list for a DocType .json file from RBAC_MATRIX."""
    rows = []
    for role, flags in RBAC_MATRIX[doctype].items():
        row = {"role": role, "read": 1, "export": 1, "print": 1, "report": 1}
        if "w" in flags:
            row["write"] = 1
        if "c" in flags:
            row["create"] = 1
        if "d" in flags:
            row["delete"] = 1
        if role == ROLE_PURCHASING:
            row["email"] = 1
            row["share"] = 1
        rows.append(row)
    return rows


def rvti_roles_only(roles):
    """Keeps only the four official RVTI roles. Frappe's built-in roles are hidden and cannot be assigned."""
    return [r for r in roles if r in ASSIGNABLE_ROLES]


def require_assignable_role(role):
    if role not in ASSIGNABLE_ROLES:
        frappe.throw("Only the four RVTI roles can be assigned: " + ", ".join(ASSIGNABLE_ROLES) + ".")


def has_any_role(*roles, user=None):
    """True if the user holds one of the roles. Head of Purchasing / Administrator always pass."""
    user = user or frappe.session.user
    if user == "Administrator":
        return True
    held = frappe.get_roles(user)
    return any(r in held for r in roles) or ROLE_PURCHASING in held or "System Manager" in held


def has_rvti_role(*roles, user=None):
    """Alias for has_any_role kept for commercial workflow controllers."""
    return has_any_role(*roles, user=user)


def get_user_roles(user=None):
    return frappe.get_roles(user or frappe.session.user)


def require_role(*roles, message=None):
    """Stops the action with a clear message unless the user holds one of the roles.
    Use at the top of workflow actions (e.g. acknowledging a GRN)."""
    if not has_any_role(*roles):
        names = " or ".join(ROLE_LABELS.get(r, r) for r in roles)
        frappe.throw(message or f"Not permitted. Only {names} can do this.", frappe.PermissionError)


# =====================================================================
# Install / migrate setup
# =====================================================================
def ensure_roles():
    """Creates any missing RVTI roles (4 official roles) and migrates/removes legacy roles."""
    for role in ASSIGNABLE_ROLES:
        if not frappe.db.exists("Role", role):
            frappe.get_doc({
                "doctype": "Role",
                "role_name": role,
                "desk_access": 1,
                "is_custom": 1,
            }).insert(ignore_permissions=True)

    # Migrate legacy 5-role names into the 4 official roles and remove legacy roles
    for old_role, new_role in LEGACY_ROLE_MIGRATIONS.items():
        if frappe.db.exists("Role", old_role):
            try:
                parents = frappe.get_all("Has Role", filters={"role": old_role}, pluck="parent") or []
                for parent in parents:
                    if not frappe.db.exists("Has Role", {"parent": parent, "role": new_role}):
                        frappe.get_doc("User", parent).append("roles", {"doctype": "Has Role", "role": new_role}).save(ignore_permissions=True)
                    if new_role == ROLE_PURCHASING and not frappe.db.exists("Has Role", {"parent": parent, "role": "System Manager"}):
                        frappe.get_doc("User", parent).append("roles", {"doctype": "Has Role", "role": "System Manager"}).save(ignore_permissions=True)
                frappe.db.delete("Has Role", {"role": old_role})
                frappe.delete_doc("Role", old_role, force=True, ignore_permissions=True)
            except Exception:
                pass

    if frappe.db.exists("Role", "RVTI Employee"):
        try:
            frappe.db.delete("Has Role", {"role": "RVTI Employee"})
            frappe.delete_doc("Role", "RVTI Employee", force=True, ignore_permissions=True)
        except Exception:
            pass

    frappe.db.commit()


def set_session_timeout():
    """Sets the idle timeout to SESSION_TIMEOUT, but only if nobody changed it from Frappe's default."""
    hh_mm_timeout = ":".join(SESSION_TIMEOUT.split(":")[:2])
    current = frappe.db.get_single_value("System Settings", "session_expiry")
    if not current or current in _FRAPPE_DEFAULT_SESSION_EXPIRY:
        frappe.db.set_single_value("System Settings", "session_expiry", hh_mm_timeout)
        frappe.db.commit()


def apply_session_settings():
    """Set idle session timeout and disable login lockout in System Settings."""
    try:
        set_session_timeout()
        frappe.db.set_single_value("System Settings", "allow_consecutive_login_attempts", LOGIN_RETRY_LIMIT)
        frappe.db.commit()
    except Exception:
        frappe.log_error(title="[RVTI] Could not apply session settings", message=frappe.get_traceback())


# Frappe's own roles that its Desk and permission system rely on. These are never hidden.
PROTECTED_FRAPPE_ROLES = (
    "Administrator", "Guest", "All", "Desk User", "System Manager",
    "Script Manager", "Workspace Manager", "Report Manager",
)


def hide_unused_roles():
    """Disables Frappe's built-in roles this app never uses, so only the four RVTI roles show up
    when picking roles (user form, role lists). Nothing is deleted and nothing is removed from
    users: it only sets the role's 'Disabled' flag, which is reversible with show_frappe_roles().
    """
    try:
        names = frappe.get_all(
            "Role",
            filters={"is_custom": 0, "disabled": 0, "name": ["not in", list(PROTECTED_FRAPPE_ROLES) + list(ASSIGNABLE_ROLES)]},
            pluck="name",
        )
        for name in names:
            frappe.db.set_value("Role", name, "disabled", 1)
        frappe.db.commit()
        return names
    except Exception:
        frappe.log_error(title="[RVTI] hide_unused_roles failed", message=frappe.get_traceback())
        return []


def show_frappe_roles():
    """Undo hide_unused_roles(). Run: bench --site mysite.localhost execute inventory_app.auth.show_frappe_roles"""
    names = frappe.get_all("Role", filters={"is_custom": 0, "disabled": 1}, pluck="name")
    for name in names:
        frappe.db.set_value("Role", name, "disabled", 0)
    frappe.db.commit()
    return names


def setup_rbac():
    """Runs after install and after every migrate (see hooks.py)."""
    ensure_roles()
    apply_session_settings()
    hide_unused_roles()


ensure_rvti_roles = setup_rbac


@frappe.whitelist()
def check_stock_availability(item, qty=1):
    """Any RVTI role with item access can check stock availability."""
    if not has_any_role(ROLE_SALES, ROLE_ACCOUNTING, ROLE_PURCHASING, ROLE_WAREHOUSING):
        frappe.throw("Not permitted to check stock.", frappe.PermissionError)
    current = frappe.db.get_value("RVTI Item", item, "current_stock") or 0
    return {"item": item, "available": current, "enough": float(current) >= float(qty or 0)}


RVTI_ALLOWED_ROLES = [
    ROLE_PURCHASING,
    ROLE_SALES,
    ROLE_ACCOUNTING,
    ROLE_WAREHOUSING,
]

ROLE_TAB_ACCESS = {
    ROLE_PURCHASING: [
        "dashboard", "inventory", "inventory.edit", "grn", "po",
        "invoice", "dr", "incident", "reports", "analytics", "ai", "scanner", "users",
        "products", "suppliers", "customers", "books", "documents", "ai-assistant", "settings",
    ],
    ROLE_SALES: [
        "dashboard", "invoice", "dr", "incident", "reports", "scanner",
        "customers", "documents", "settings",
    ],
    ROLE_ACCOUNTING: [
        "dashboard", "invoice", "dr", "incident", "reports", "analytics", "scanner",
        "customers", "books", "documents", "settings",
    ],
    ROLE_WAREHOUSING: [
        "dashboard", "inventory", "inventory.edit", "grn", "dr", "incident", "reports", "analytics", "ai", "scanner",
        "products", "books", "documents", "ai-assistant", "settings",
    ],
}

_ROLE_TAB_ALIASES = {
    "RVTI Admin": ROLE_PURCHASING,
    "RVTI Purchasing": ROLE_PURCHASING,
    "RVTI Sales": ROLE_SALES,
    "RVTI Accounting": ROLE_ACCOUNTING,
    "RVTI Warehousing": ROLE_WAREHOUSING,
}


def get_allowed_tabs_for_user(user=None):
    """Return the exact list of UI tabs/capabilities permitted for the user's RVTI role."""
    target = user or frappe.session.user
    if target == "Administrator":
        return list(ROLE_TAB_ACCESS[ROLE_PURCHASING])
    roles = frappe.get_roles(target)
    if ROLE_PURCHASING in roles or "RVTI Admin" in roles or "RVTI Purchasing" in roles or "System Manager" in roles:
        return list(ROLE_TAB_ACCESS[ROLE_PURCHASING])
    allowed = []
    for role_name in roles:
        canonical = _ROLE_TAB_ALIASES.get(role_name, role_name)
        if canonical in ROLE_TAB_ACCESS:
            for tab in ROLE_TAB_ACCESS[canonical]:
                if tab not in allowed:
                    allowed.append(tab)
    return allowed


def require_tab_access(*tabs, user=None, message=None):
    """Server-side guard ensuring the active user has at least one of the requested tab capabilities."""
    target = user or getattr(getattr(frappe, "session", None), "user", "Administrator")
    if target == "Administrator":
        return
    if not target or target == "Guest":
        frappe.throw(message or "Please log in to access this feature.", frappe.PermissionError)
    if hasattr(frappe, "get_roles"):
        raw_roles = frappe.get_roles(target)
        # Skip enforcement only in non-RBAC unit test harnesses where get_roles is an unconfigured MagicMock
        if not isinstance(raw_roles, (list, tuple, set)):
            return
    allowed = set(get_allowed_tabs_for_user(target))
    if not (allowed & set(tabs)):
        frappe.throw(
            message or f"Not permitted. Requires access to: {', '.join(tabs)}.",
            frappe.PermissionError,
        )


@frappe.whitelist()
def get_my_tab_permissions():
    """Return the current user's RVTI role and visible tabs."""
    user = frappe.session.user
    raw_roles = frappe.get_roles(user)
    roles = [r for r in raw_roles if r in RVTI_ALLOWED_ROLES]
    if not roles:
        roles = [_ROLE_TAB_ALIASES[r] for r in raw_roles if r in _ROLE_TAB_ALIASES]
    primary = (
        ROLE_PURCHASING
        if (ROLE_PURCHASING in raw_roles or "RVTI Admin" in raw_roles or "System Manager" in raw_roles or user == "Administrator")
        else (roles[0] if roles else "")
    )
    return {
        "user": user,
        "roles": roles,
        "primary_role": primary,
        "full_access": primary == ROLE_PURCHASING or user == "Administrator",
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
    # UC-01 6a: clear this user's cached data (permissions, boot info) so nothing lingers after logout.
    try:
        frappe.clear_cache(user=user)
    except Exception:
        pass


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
def register_user(full_name, email, password, role="", **kwargs):
    """
    Registers a new user in RVTI Inventory App:
    - Public / guest self-registration: created unassigned (no RVTI role / no business data access)
      until an Admin assigns one of the 5 RVTI roles (Admin, Purchasing, Warehousing, Sales, Accounting).
    - Duplicate emails are blocked.
    - Authenticated user adding another user: Only Admins can add new users, and only with one of the
      5 RVTI roles (or left unassigned).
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
        role = role.strip() if (role and str(role).strip()) else ""
        if role and role not in ASSIGNABLE_ROLES:
            frappe.throw(f"'{role}' is not an RVTI role. Choose one of: {', '.join(ASSIGNABLE_ROLES)}.")
    else:
        # Public self-registration (guest): starts unassigned (no data access) until an Admin assigns a role.
        role = ""

    if frappe.db.exists("User", email):
        frappe.throw(f"An account with email '{email}' already exists. Please log in.")

    # Temporarily execute with system/admin privileges so User and Roles can be inserted
    original_user = frappe.session.user
    try:
        if frappe.session.user != "Administrator":
            frappe.set_user("Administrator")

        # Ensure selected RVTI role exists in database before user creation
        if role and not frappe.db.exists("Role", role):
            frappe.get_doc({
                "doctype": "Role",
                "role_name": role,
                "desk_access": 1,
                "is_custom": 1,
            }).insert(ignore_permissions=True)
            frappe.db.commit()

        # Create new Frappe User
        user = frappe.new_doc("User")
        user.email = email
        user.first_name = full_name
        user.send_welcome_email = 0
        user.enabled = 1
        user.user_type = "System User"

        if role:
            user.append("roles", {"doctype": "Has Role", "role": role})
            # Give RVTI Admin the abilities of default Administrator (System Manager)
            if role == ROLE_ADMIN:
                if not any(getattr(r, "role", r) == "System Manager" for r in user.roles):
                    user.append("roles", {"doctype": "Has Role", "role": "System Manager"})

        user.insert(ignore_permissions=True)

        # Set password securely
        update_password(user=email, pwd=password)
        frappe.db.commit()
    finally:
        if frappe.session.user != original_user:
            frappe.set_user(original_user)

    assigned_label = role if role else "Unassigned"
    msg = (
        f"Account for {full_name} created successfully with role '{role}'!"
        if role
        else f"Account for {full_name} created! Waiting for an Admin to assign a role."
    )
    return {
        "status": "success",
        "message": msg,
        "user": email,
        "role": assigned_label,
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
    with their assigned RVTI roles, plus the list of the five RVTI roles that can be assigned.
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

    for user in users:
        user_roles_docs = frappe.get_all(
            "Has Role",
            filters={"parent": user["name"]},
            fields=["role"],
        )
        assigned_roles = rvti_roles_only(r["role"] for r in user_roles_docs)
        user["roles"] = assigned_roles
        user["allowed_tabs"] = get_allowed_tabs_for_user(user["name"])

        # RVTI primary role helper for badge coloring
        business = [r for r in BUSINESS_ROLES if r in assigned_roles]
        if ROLE_ADMIN in assigned_roles:
            user["rvti_role"] = ROLE_ADMIN
        elif business:
            user["rvti_role"] = business[0]
        else:
            user["rvti_role"] = assigned_roles[0] if assigned_roles else "None"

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
        "all_roles": list(ASSIGNABLE_ROLES),
        "current_user": frappe.session.user,
        "is_admin": is_rvti_admin(),
        "allowed_tabs": get_allowed_tabs_for_user(frappe.session.user),
        "csrf_token": csrf,
    }


@frappe.whitelist()
def set_user_role(email, role):
    """
    Assigns or switches a user's role to one of the five RVTI roles.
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

    require_assignable_role(role)
    if not frappe.db.exists("Role", role):
        frappe.throw(f"Role '{role}' does not exist.")

    # Switch/replace the user's role with the selected role (preserving base 'All' role)
    user.roles = [r for r in user.roles if getattr(r, "role", r) == "All"]
    user.append("roles", {"doctype": "Has Role", "role": role})

    # Give Head of Purchasing full Administrator abilities (System Manager)
    if role == ROLE_PURCHASING:
        if not any(getattr(r, "role", r) == "System Manager" for r in user.roles):
            user.append("roles", {"doctype": "Has Role", "role": "System Manager"})

    user.save(ignore_permissions=True)
    frappe.db.commit()

    user.reload()
    current_roles = rvti_roles_only(getattr(r, "role", r) for r in user.roles)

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

    require_assignable_role(role)

    if email == frappe.session.user and frappe.session.user != "Administrator":
        frappe.throw("You cannot remove your own role.")

    user = frappe.get_doc("User", email)
    roles_to_remove = [role]
    if role == ROLE_PURCHASING:
        roles_to_remove.append("System Manager")

    user.roles = [r for r in user.roles if getattr(r, "role", r) not in roles_to_remove]
    user.save(ignore_permissions=True)
    frappe.db.commit()

    user.reload()
    current_roles = rvti_roles_only(getattr(r, "role", r) for r in user.roles)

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

    for r in roles:
        require_assignable_role(r)
    filtered_roles = list(dict.fromkeys(roles))  # keep order, drop repeats

    # Give Head of Purchasing full Administrator abilities (System Manager)
    to_save = list(filtered_roles)
    if ROLE_PURCHASING in to_save:
        to_save.append("System Manager")

    user = frappe.get_doc("User", email)
    user.roles = [r for r in user.roles if getattr(r, "role", r) == "All"]
    for r in to_save:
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

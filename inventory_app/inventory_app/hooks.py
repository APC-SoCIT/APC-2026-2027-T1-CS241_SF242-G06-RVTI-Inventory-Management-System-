app_name = "inventory_app"
app_title = "RVTI Inventory App"
app_publisher = "Ced"
app_description = "RVTI Inventory and Supply Management System"
app_email = "cedencom@rvti.com"
app_license = "mit"

# ── Custom Roles (5 roles: Admin + 4 SRS Department Roles) ───────
# The roles themselves are created by inventory_app.auth.setup_rbac (see below).
# Job roles: Head of Purchasing, Warehousing Officer, Head of Sales, Head of Accounting.
# New self-registrations start unassigned (no data access) until an admin assigns a role.
roles = [
    {"role_name": "RVTI Admin", "desk_access": 1, "is_custom": 1},
    {"role_name": "RVTI Purchasing", "desk_access": 1, "is_custom": 1},
    {"role_name": "RVTI Warehousing", "desk_access": 1, "is_custom": 1},
    {"role_name": "RVTI Sales", "desk_access": 1, "is_custom": 1},
    {"role_name": "RVTI Accounting", "desk_access": 1, "is_custom": 1},
]

# ── Create the roles and set the 15-minute idle timeout ──────────
after_install = "inventory_app.auth.setup_rbac"
after_migrate = "inventory_app.auth.setup_rbac"

# ── Login / Logout Audit Hooks ───────────────────────────────────
on_login  = "inventory_app.auth.on_login"
on_logout = "inventory_app.auth.on_logout"

# ── Website Route Rules for Custom Auth Page ─────────────────────
website_route_rules = [
    {"from_route": "/rvti-login", "to_route": "login"},
    {"from_route": "/rvti-roles", "to_route": "role_manager"},
    {"from_route": "/rvti-demo", "to_route": "rvti_demo"},
    {"from_route": "/rvti-ui", "to_route": "rvti_demo"},
]

home_page = "role_manager"

# ── Include Desk JS for Quick Navigation Navbar Button ──────────
app_include_js = "/assets/inventory_app/js/desk.js"

# ── Role list in Desk shows only the 5 RVTI roles by default ─────
doctype_list_js = {"Role": "public/js/role_list.js"}




# ── Scheduler (uncomment when adding AI) ─────────────────────────
# scheduler_events = {
#     "daily": ["inventory_app.ai.review_queue.process_pending_reviews"],
# }

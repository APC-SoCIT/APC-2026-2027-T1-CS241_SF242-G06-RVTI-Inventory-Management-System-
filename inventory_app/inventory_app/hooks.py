app_name = "inventory_app"
app_title = "RVTI Inventory App"
app_publisher = "Ced"
app_description = "RVTI Inventory and Supply Management System"
app_email = "cedencom@rvti.com"
app_license = "mit"

# ── Custom Roles (created automatically on install) ──────────────
roles = [
    {
        "role_name": "RVTI Admin",
        "desk_access": 1,
        "is_custom": 1,
    },
    {
        "role_name": "RVTI Employee",
        "desk_access": 1,
        "is_custom": 1,
    },
    {"role_name": "RVTI Purchasing", "desk_access": 1, "is_custom": 1},
    {"role_name": "RVTI Warehousing", "desk_access": 1, "is_custom": 1},
    {"role_name": "RVTI Sales", "desk_access": 1, "is_custom": 1},
    {"role_name": "RVTI Accounting", "desk_access": 1, "is_custom": 1},
]

# Create department roles and seed initial data on install; keep roles synced on migrate
after_install = [
    "inventory_app.auth.ensure_rvti_roles",
    "inventory_app.seed.run_full_seed",
]
after_migrate = "inventory_app.auth.ensure_rvti_roles"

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




# ── Scheduler (uncomment when adding AI) ─────────────────────────
# scheduler_events = {
#     "daily": ["inventory_app.ai.review_queue.process_pending_reviews"],
# }

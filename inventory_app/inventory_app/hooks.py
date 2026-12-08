app_name = "inventory_app"
app_title = "RVTI Inventory App"
app_publisher = "Ced"
app_description = "RVTI Inventory and Supply Management System"
app_email = "cedencom@rvti.com"
app_license = "mit"

# ── Custom Roles (4 official SRS roles; Head of Purchasing = full access) ─
# The roles themselves are created by inventory_app.auth.setup_rbac (see below).
# New self-registrations start unassigned (no data access) until Head of Purchasing assigns a role.
roles = [
    {"role_name": "Head of Purchasing", "desk_access": 1, "is_custom": 1},
    {"role_name": "Warehousing Officer", "desk_access": 1, "is_custom": 1},
    {"role_name": "Head of Sales", "desk_access": 1, "is_custom": 1},
    {"role_name": "Head of Accounting", "desk_access": 1, "is_custom": 1},
]

# Create the 4 roles, hide unused Frappe roles, apply session rules, and seed data on install; sync RBAC on migrate
after_install = [
    "inventory_app.auth.setup_rbac",
    "inventory_app.seed.run_full_seed",
]
after_migrate = "inventory_app.auth.setup_rbac"

# ── Login / Logout Audit Hooks ───────────────────────────────────
on_login  = "inventory_app.auth.on_login"
on_logout = "inventory_app.auth.on_logout"

# ── Website Route Rules for Custom Auth Page ─────────────────────
website_route_rules = [
    {"from_route": "/rvti-login", "to_route": "login"},
    {"from_route": "/rvti-roles", "to_route": "role_manager"},
    {"from_route": "/rvti-portal", "to_route": "rvti_portal"},
    {"from_route": "/rvti-demo", "to_route": "rvti_portal"},
    {"from_route": "/rvti-ui", "to_route": "rvti_portal"},
]

home_page = "rvti_portal"

# ── Include Desk JS for Quick Navigation Navbar Button ──────────
app_include_js = "/assets/inventory_app/js/desk.js"

# ── Role list in Desk shows only the 4 RVTI roles by default ─────
doctype_list_js = {"Role": "public/js/role_list.js"}




# ── AI Intelligence Layer — Whitelisted API Methods ──────────────
# These are callable from Frappe Desk JS via frappe.call()
# No explicit registration needed — @frappe.whitelist() in each module
# handles it. Listed here for documentation:
#
#   inventory_app.ai.material_recommender.suggest_materials
#   inventory_app.ai.material_recommender.generate_restock_recommendation
#   inventory_app.ai.material_recommender.get_project_types
#   inventory_app.ai.hitl_controller.approve_recommendation
#   inventory_app.ai.hitl_controller.reject_recommendation
#   inventory_app.ai.hitl_controller.update_recommendation_item
#   inventory_app.ai.duplicate_po_detector.check_duplicate_po
#   inventory_app.ai.low_stock_alert.get_low_stock_items
#   inventory_app.ai.low_stock_alert.get_low_stock_summary

# ── Scheduler — Low Stock Daily Alert ────────────────────────────
scheduler_events = {
    "daily": [
        "inventory_app.ai.low_stock_alert.process_daily_low_stock_alerts",
    ],
}

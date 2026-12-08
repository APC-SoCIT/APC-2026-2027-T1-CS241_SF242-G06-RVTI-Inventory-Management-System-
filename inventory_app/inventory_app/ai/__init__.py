# RVTI AI Intelligence Layer
# Human-in-the-Loop Material Recommender, Duplicate PO Detection, Low Stock Alerts

import frappe

HITL_REVIEW_ROLES = {"Head of Purchasing", "Warehousing Officer", "System Manager", "RVTI Admin", "RVTI Purchasing", "RVTI Warehousing"}
AI_READ_ROLES = HITL_REVIEW_ROLES | {"Head of Sales", "Head of Accounting", "RVTI Sales", "RVTI Accounting"}


def to_float(value, default=0.0):
    """Safely coerce numeric or blank/string values to float."""
    try:
        return float(value or 0.0)
    except (TypeError, ValueError):
        return float(default)


def require_ai_role(allowed_roles=HITL_REVIEW_ROLES, message=None, frappe_mod=None):
    """Enforce server-side role checks across AI endpoints.

    Supports both live Frappe sessions and mocked unit-test harnesses where
    ``frappe.get_roles`` is only attached during RBAC tests.
    """
    active_frappe = frappe_mod or frappe
    user = getattr(getattr(active_frappe, "session", None), "user", "Administrator")
    if user == "Administrator":
        return
    if not user or user == "Guest":
        active_frappe.throw(
            message or "Please log in to use AI features.",
            getattr(active_frappe, "PermissionError", Exception),
        )
    if hasattr(active_frappe, "get_roles"):
        roles = set(active_frappe.get_roles(user) or [])
        if not (roles & set(allowed_roles)):
            active_frappe.throw(
                message
                or "Only Head of Purchasing or Warehousing Officer can modify or approve AI recommendations.",
                getattr(active_frappe, "PermissionError", Exception),
            )


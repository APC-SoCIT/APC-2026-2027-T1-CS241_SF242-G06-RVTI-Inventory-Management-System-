"""
RVTI Low Stock Alert Module
============================
Monitors inventory items for low-stock conditions by comparing current
stock levels against reorder thresholds.

Provides both:
1. Integration with AI Recommendations (called during suggestion generation)
2. Standalone API for dashboard widgets and scheduled alerts
"""

import frappe
from frappe import _

from inventory_app.ai import AI_READ_ROLES, require_ai_role


def check_low_stock_for_recommendation(recommendation_doc):
    """
    Check which items in a recommendation are below their reorder level.
    Called by the Material Recommender during suggestion generation.

    Args:
        recommendation_doc: RVTI AI Recommendation document object.

    Returns:
        list of warning strings for items below reorder level.
    """
    warnings = []

    if not recommendation_doc.items:
        return warnings

    for row in recommendation_doc.items:
        item_code = row.item if isinstance(row.item, str) else getattr(row, "item", None)
        if not item_code:
            continue

        try:
            item_doc = frappe.get_doc("RVTI Item", item_code)
        except frappe.DoesNotExistError:
            continue

        current_stock = item_doc.current_stock or 0
        reorder_level = item_doc.reorder_level or 0

        if reorder_level > 0 and current_stock <= reorder_level:
            urgency = _classify_urgency(current_stock, reorder_level)
            warnings.append(
                "🔴 {urgency} — {item_name} ({item_code}): "
                "Stock={current_stock} {unit}, Reorder Level={reorder_level} {unit}".format(
                    urgency=urgency,
                    item_name=item_doc.item_name,
                    item_code=item_code,
                    current_stock=current_stock,
                    reorder_level=reorder_level,
                    unit=item_doc.unit or "",
                )
            )

    return warnings


def _classify_urgency(current_stock, reorder_level):
    """
    Classify the urgency level of a low-stock item.

    Returns:
        str: "CRITICAL", "WARNING", or "NOTICE"
    """
    if current_stock <= 0:
        return "CRITICAL (Out of Stock)"
    elif current_stock <= reorder_level * 0.25:
        return "CRITICAL (Nearly Depleted)"
    elif current_stock <= reorder_level * 0.5:
        return "WARNING (Below 50%)"
    else:
        return "NOTICE (At Reorder Level)"


@frappe.whitelist()
def get_low_stock_items():
    """
    Standalone API: Returns all items currently at or below reorder level.
    Used by dashboard widgets and scheduled alert jobs.

    Returns:
        dict with:
          - total_alerts (int)
          - critical (list): Items at 0 or below 25% of reorder level
          - warning (list): Items at 25-50% of reorder level
          - notice (list): Items at 50-100% of reorder level
    """
    require_ai_role(
        AI_READ_ROLES,
        message=_("Please log in with an assigned RVTI role to view low-stock alerts."),
        frappe_mod=frappe,
    )
    items = frappe.get_all(
        "RVTI Item",
        filters={"reorder_level": [">", 0]},
        fields=[
            "name as item_code",
            "item_name",
            "category",
            "unit",
            "unit_price",
            "current_stock",
            "reorder_level",
            "warehouse",
            "status",
        ],
        order_by="current_stock asc",
    )

    critical = []
    warning = []
    notice = []

    for item in items:
        current_stock = item.get("current_stock", 0) or 0
        reorder_level = item.get("reorder_level", 0) or 0

        if current_stock > reorder_level:
            continue  # Stock is fine

        urgency = _classify_urgency(current_stock, reorder_level)
        alert = {
            "item_code": item["item_code"],
            "item_name": item.get("item_name", ""),
            "category": item.get("category", ""),
            "unit": item.get("unit", ""),
            "current_stock": current_stock,
            "reorder_level": reorder_level,
            "deficit": round(reorder_level - current_stock, 2),
            "urgency": urgency,
            "warehouse": item.get("warehouse", ""),
        }

        if "CRITICAL" in urgency:
            critical.append(alert)
        elif "WARNING" in urgency:
            warning.append(alert)
        else:
            notice.append(alert)

    return {
        "total_alerts": len(critical) + len(warning) + len(notice),
        "critical": critical,
        "warning": warning,
        "notice": notice,
    }


@frappe.whitelist()
def get_low_stock_summary():
    """
    Lightweight summary for the dashboard KPI card.

    Returns:
        dict with total_alerts, critical_count, warning_count, notice_count.
    """
    result = get_low_stock_items()
    return {
        "total_alerts": result["total_alerts"],
        "critical_count": len(result["critical"]),
        "warning_count": len(result["warning"]),
        "notice_count": len(result["notice"]),
    }


def process_daily_low_stock_alerts():
    """Scheduled daily job: scan low-stock items and record an alert digest when triggered."""
    result = get_low_stock_items()
    if result["total_alerts"] <= 0:
        return result

    top_items = [
        f"- {a['item_name']} ({a['item_code']}): {a['current_stock']} / {a['reorder_level']} {a['unit']} [{a['urgency']}]"
        for a in (result["critical"] + result["warning"] + result["notice"])[:15]
    ]
    if hasattr(frappe, "log_error"):
        frappe.log_error(
            title=f"[RVTI AI] Daily Low-Stock Digest ({result['total_alerts']} alert(s))",
            message="\n".join(top_items),
        )
    return result


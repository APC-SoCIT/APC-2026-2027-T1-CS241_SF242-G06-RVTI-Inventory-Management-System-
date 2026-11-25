"""
RVTI Material Recommender Engine
================================
Core AI suggestion logic for the Human-in-the-Loop (HITL) inventory system.

Given a project type and dimensional parameters (area, volume, length),
this module queries the RVTI Item catalog, applies construction material
ratio formulas, checks live warehouse stock, and generates a draft
Bill of Materials (BOM) recommendation.

All suggestions are strictly advisory — they are saved as "Pending Review"
and require explicit human approval via the HITL Controller before any
stock movements or purchase orders are created.
"""

import frappe
import time
from frappe import _


# ─────────────────────────────────────────────────────────────────────
# Construction Material Ratio Tables
# ─────────────────────────────────────────────────────────────────────
# These ratios define how much of each material category is typically
# needed per unit of measurement (sq.m, cu.m, or linear meter) for
# common Philippine construction project types.
#
# Format: { "item_category": { "unit": ratio_per_unit } }
# The engine matches items from the RVTI Item catalog by category.
#
# Sources: Philippine construction estimating standards (DPWH guidelines),
# adapted for RVTI's product catalog (Aggregates, Fluids, Synthetics).
# ─────────────────────────────────────────────────────────────────────

PROJECT_MATERIAL_RATIOS = {
    "Foundation / Footing": {
        "description": "Concrete foundations and column footings",
        "primary_unit": "volume_cum",
        "ratios": {
            "Aggregates": {"bags": 9.0, "m³": 0.5, "tons": 0.9, "kg": 40.0},
            "Fluids": {"L": 180.0, "liters": 180.0},
            "Synthetics": {"pcs": 12.0, "kg": 8.0},
        },
    },
    "Structural Framing": {
        "description": "Columns, beams, and structural steel framing",
        "primary_unit": "area_sqm",
        "ratios": {
            "Aggregates": {"bags": 0.6, "m³": 0.04, "tons": 0.05},
            "Synthetics": {"pcs": 3.0, "kg": 2.5},
        },
    },
    "Masonry / Blockwork": {
        "description": "CHB walls and block laying",
        "primary_unit": "area_sqm",
        "ratios": {
            "Aggregates": {"bags": 0.5, "m³": 0.02, "pcs": 12.5, "tons": 0.04},
            "Fluids": {"L": 8.0, "liters": 8.0},
        },
    },
    "Waterproofing": {
        "description": "Waterproofing membranes and coatings",
        "primary_unit": "area_sqm",
        "ratios": {
            "Aggregates": {"bags": 0.4, "tons": 0.1},
            "Fluids": {"L": 1.5, "liters": 1.5},
            "Synthetics": {"pcs": 0.3, "kg": 0.5},
        },
    },
    "Flooring / Tiling": {
        "description": "Floor tile installation and leveling",
        "primary_unit": "area_sqm",
        "ratios": {
            "Aggregates": {"bags": 0.3, "m³": 0.01, "tons": 0.02},
            "Synthetics": {"pcs": 1.1, "kg": 0.5},
            "Fluids": {"L": 0.5, "liters": 0.5},
        },
    },
    "Roofing": {
        "description": "Roof sheeting, trusses, and flashings",
        "primary_unit": "area_sqm",
        "ratios": {
            "Synthetics": {"pcs": 1.2, "kg": 0.8},
        },
    },
    "Plumbing Rough-In": {
        "description": "PVC piping and fittings for plumbing",
        "primary_unit": "length_m",
        "ratios": {
            "Synthetics": {"pcs": 1.0, "kg": 0.5},
            "Fluids": {"L": 0.3, "liters": 0.3},
        },
    },
    "Electrical Rough-In": {
        "description": "Electrical conduit, wiring, and fittings",
        "primary_unit": "length_m",
        "ratios": {
            "Synthetics": {"pcs": 1.5, "kg": 0.5},
        },
    },
    "Painting / Finishing": {
        "description": "Interior and exterior painting and finishing",
        "primary_unit": "area_sqm",
        "ratios": {
            "Fluids": {"L": 0.3, "liters": 0.3},
            "Synthetics": {"pcs": 0.05, "kg": 0.1},
        },
    },
    "Road / Pavement": {
        "description": "Road base, asphalt or concrete pavement",
        "primary_unit": "area_sqm",
        "ratios": {
            "Aggregates": {"bags": 0.8, "m³": 0.15, "tons": 0.3},
            "Fluids": {"L": 20.0, "liters": 20.0},
        },
    },
    "General Construction": {
        "description": "General-purpose construction materials",
        "primary_unit": "area_sqm",
        "ratios": {
            "Aggregates": {"bags": 0.4, "m³": 0.03, "tons": 0.05},
            "Fluids": {"L": 5.0, "liters": 5.0},
            "Synthetics": {"pcs": 2.0, "kg": 1.0},
        },
    },
}

CATEGORY_ALIASES = {
    "Synthetic Materials": "Synthetics",
}


def _normalize_category(category):
    """Map legacy category labels (e.g. 'Synthetic Materials') to catalog name ('Synthetics')."""
    return CATEGORY_ALIASES.get(category, category)


def _get_primary_dimension(doc):
    """
    Determine the primary dimensional value from the recommendation document.
    Falls back through volume → area → length → default of 1.0.
    """
    project_type = doc.get("project_type", "General Construction")
    ratios = PROJECT_MATERIAL_RATIOS.get(project_type, PROJECT_MATERIAL_RATIOS["General Construction"])
    primary_unit = ratios.get("primary_unit", "area_sqm")

    value = doc.get(primary_unit) or 0
    if value > 0:
        return value

    # Fallback chain
    for field in ("volume_cum", "area_sqm", "length_m"):
        v = doc.get(field) or 0
        if v > 0:
            return v

    return 1.0


def _get_matching_items(category_filter=None):
    """
    Fetch all RVTI Items from the database, optionally filtered by category.
    Returns a list of dicts with item_code, item_name, category, unit,
    unit_price, current_stock, reorder_level, warehouse.
    """
    filters = {}
    if category_filter:
        filters["category"] = category_filter

    items = frappe.get_all(
        "RVTI Item",
        filters=filters,
        fields=[
            "name as item_code",
            "item_name",
            "category",
            "unit",
            "unit_price",
            "current_stock",
            "reorder_level",
            "warehouse",
        ],
        order_by="category asc, item_name asc",
    )
    return items


def _calculate_suggestions(project_type, dimension_value, items, category_filter=None):
    """
    Apply material ratio formulas to generate quantity suggestions.

    For each item in the catalog that matches the project type's required
    categories and units, calculate: suggested_qty = ratio × dimension_value.

    Returns a list of suggestion dicts ready to be inserted as child rows.
    """
    ratios = PROJECT_MATERIAL_RATIOS.get(project_type, PROJECT_MATERIAL_RATIOS["General Construction"])
    category_ratios = ratios.get("ratios", {})

    suggestions = []

    for item in items:
        raw_cat = item.get("category", "")
        cat = _normalize_category(raw_cat)
        unit = item.get("unit", "")

        # Skip if this category isn't relevant to the project type
        if cat not in category_ratios:
            continue

        # Skip if category filter is set and doesn't match
        if category_filter and _normalize_category(category_filter) != cat:
            continue

        unit_ratios = category_ratios[cat]

        # Find the matching ratio for this item's unit
        if unit not in unit_ratios:
            continue

        ratio = unit_ratios[unit]
        suggested_qty = round(ratio * dimension_value, 2)

        if suggested_qty <= 0:
            continue

        current_stock = item.get("current_stock", 0) or 0

        # Determine stock status
        if current_stock >= suggested_qty:
            stock_status = "Sufficient"
            shortage_qty = 0
        elif current_stock > 0:
            stock_status = "Partial"
            shortage_qty = round(suggested_qty - current_stock, 2)
        else:
            stock_status = "Shortage"
            shortage_qty = suggested_qty

        suggestions.append({
            "item": item["item_code"],
            "item_name": item.get("item_name", ""),
            "category": raw_cat,
            "suggested_qty": suggested_qty,
            "approved_qty": suggested_qty,  # Default approved = suggested
            "unit": unit,
            "current_stock": current_stock,
            "warehouse": item.get("warehouse", ""),
            "stock_status": stock_status,
            "shortage_qty": shortage_qty,
            "unit_price": item.get("unit_price", 0),
            "estimated_cost": round(suggested_qty * (item.get("unit_price", 0) or 0), 2),
            "source": "AI Suggested",
        })

    return suggestions


def _calculate_confidence(suggestions, total_categories_needed):
    """
    Calculate a simple confidence score based on catalog coverage.
    Higher score = more of the needed material categories were found
    in the RVTI Item catalog.
    """
    if not total_categories_needed:
        return 50.0

    categories_found = len(set(s["category"] for s in suggestions))
    coverage = categories_found / total_categories_needed
    base_confidence = min(coverage * 100, 95.0)

    # Penalize if many items have shortages
    if suggestions:
        shortage_ratio = sum(1 for s in suggestions if s["stock_status"] != "Sufficient") / len(suggestions)
        base_confidence -= shortage_ratio * 10

    return round(max(base_confidence, 10.0), 1)


@frappe.whitelist()
def suggest_materials(recommendation_id):
    """
    Main entry point: Generate AI material suggestions for a recommendation.

    This is called from the Frappe Desk UI via the "✨ Generate AI Suggestions" button.

    Args:
        recommendation_id: Name of the RVTI AI Recommendation document.

    Returns:
        dict with status, total_items, and summary information.
    """
    start_time = time.time()

    doc = frappe.get_doc("RVTI AI Recommendation", recommendation_id)

    if doc.status not in ("Draft", "Pending Review"):
        frappe.throw(_("Cannot generate suggestions for a recommendation in status '{0}'.").format(doc.status))

    project_type = doc.project_type
    if not project_type:
        frappe.throw(_("Please select a Project Type before generating suggestions."))

    # Get dimensional parameter
    dimension_value = _get_primary_dimension(doc)

    # Fetch matching items from catalog
    items = _get_matching_items(category_filter=doc.category_filter or None)

    if not items:
        frappe.throw(_("No items found in the RVTI Item catalog. Please add items first."))

    # Calculate suggestions
    suggestions = _calculate_suggestions(
        project_type,
        dimension_value,
        items,
        category_filter=doc.category_filter or None,
    )

    # Clear existing items and populate with new suggestions
    doc.items = []
    for s in suggestions:
        doc.append("items", s)

    # Calculate confidence
    ratios = PROJECT_MATERIAL_RATIOS.get(project_type, PROJECT_MATERIAL_RATIOS["General Construction"])
    total_categories = len(ratios.get("ratios", {}))
    doc.ai_confidence = _calculate_confidence(suggestions, total_categories)

    # Set metadata
    elapsed_ms = int((time.time() - start_time) * 1000)
    doc.ai_generation_time_ms = elapsed_ms
    doc.ai_model_version = "rvti-recommender-v1"
    doc.status = "Pending Review"

    # Run low-stock alert check
    from inventory_app.ai.low_stock_alert import check_low_stock_for_recommendation
    low_stock_warnings = check_low_stock_for_recommendation(doc)
    if low_stock_warnings:
        doc.low_stock_alerts = "\n".join(low_stock_warnings)

    # Run duplicate PO detection
    from inventory_app.ai.duplicate_po_detector import check_duplicate_po_for_recommendation
    dup_result = check_duplicate_po_for_recommendation(doc)
    if dup_result.get("has_duplicates"):
        doc.duplicate_po_warning = 1
        doc.duplicate_po_details = dup_result.get("details", "")

    doc.save(ignore_permissions=True)
    frappe.db.commit()

    return {
        "status": "success",
        "total_items": len(suggestions),
        "items_in_stock": doc.items_in_stock,
        "items_shortage": doc.items_shortage,
        "total_estimated_cost": doc.total_estimated_cost,
        "ai_confidence": doc.ai_confidence,
        "generation_time_ms": elapsed_ms,
    }


@frappe.whitelist()
def get_project_types():
    """Return the list of supported project types and their descriptions."""
    return [
        {"type": k, "description": v["description"], "primary_unit": v["primary_unit"]}
        for k, v in PROJECT_MATERIAL_RATIOS.items()
    ]


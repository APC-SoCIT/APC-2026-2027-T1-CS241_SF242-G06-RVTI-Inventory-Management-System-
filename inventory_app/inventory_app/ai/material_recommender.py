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
import re
import time
from frappe import _

from inventory_app.ai import AI_READ_ROLES, HITL_REVIEW_ROLES, require_ai_role, to_float


RESTOCK_PROJECT_TYPE = "Inventory Restock"
DEFAULT_SLAB_THICKNESS_M = 0.15

# Note: "L" represents bulk water ratio in unit tests (e.g. mixing water),
# while "liters" represents packaged construction chemical coatings/primers
# in RVTI's live catalog (Boysen, Optimastic, Epoxy Primer).
PROJECT_MATERIAL_RATIOS = {
    "Foundation / Footing": {
        "description": "Concrete foundations and column footings",
        "primary_unit": "volume_cum",
        "ratios": {
            "Aggregates": {"bags": 9.0, "m³": 0.5, "tons": 0.9, "kg": 40.0},
            "Fluids": {"L": 180.0, "liters": 1.5},
            "Synthetics": {"pcs": 0.25, "kg": 0.5},
        },
    },
    "Structural Framing": {
        "description": "Columns, beams, and structural steel framing",
        "primary_unit": "area_sqm",
        "ratios": {
            "Aggregates": {"bags": 0.6, "m³": 0.04, "tons": 0.05},
            "Synthetics": {"pcs": 0.2, "kg": 0.3},
        },
    },
    "Masonry / Blockwork": {
        "description": "CHB walls and block laying",
        "primary_unit": "area_sqm",
        "ratios": {
            "Aggregates": {"bags": 0.5, "m³": 0.02, "pcs": 12.5, "tons": 0.04},
            "Fluids": {"L": 8.0, "liters": 0.4},
        },
    },
    "Waterproofing": {
        "description": "Waterproofing membranes and coatings",
        "primary_unit": "area_sqm",
        "ratios": {
            "Aggregates": {"bags": 0.4, "tons": 0.05},
            "Fluids": {"L": 1.5, "liters": 0.6},
            "Synthetics": {"pcs": 0.15, "kg": 0.5},
        },
    },
    "Flooring / Tiling": {
        "description": "Floor tile installation and leveling",
        "primary_unit": "area_sqm",
        "ratios": {
            "Aggregates": {"bags": 0.3, "m³": 0.01, "tons": 0.02},
            "Synthetics": {"pcs": 0.2, "kg": 0.3},
            "Fluids": {"L": 0.5, "liters": 0.4},
        },
    },
    "Roofing": {
        "description": "Roof sheeting, trusses, and flashings",
        "primary_unit": "area_sqm",
        "ratios": {
            "Synthetics": {"pcs": 0.2, "kg": 0.4},
        },
    },
    "Plumbing Rough-In": {
        "description": "PVC piping and fittings for plumbing",
        "primary_unit": "length_m",
        "ratios": {
            "Synthetics": {"pcs": 0.5, "kg": 0.25},
            "Fluids": {"L": 0.3, "liters": 0.2},
        },
    },
    "Electrical Rough-In": {
        "description": "Electrical conduit, wiring, and fittings",
        "primary_unit": "length_m",
        "ratios": {
            "Synthetics": {"pcs": 0.5, "kg": 0.2},
        },
    },
    "Painting / Finishing": {
        "description": "Interior and exterior painting and finishing",
        "primary_unit": "area_sqm",
        "ratios": {
            "Fluids": {"L": 0.3, "liters": 0.25},
            "Synthetics": {"pcs": 0.05, "kg": 0.1},
        },
    },
    "Road / Pavement": {
        "description": "Road base, asphalt or concrete pavement",
        "primary_unit": "area_sqm",
        "ratios": {
            "Aggregates": {"bags": 0.8, "m³": 0.15, "tons": 0.3},
            "Fluids": {"L": 20.0, "liters": 1.0},
        },
    },
    "General Construction": {
        "description": "General-purpose construction materials",
        "primary_unit": "area_sqm",
        "ratios": {
            "Aggregates": {"bags": 0.4, "m³": 0.03, "tons": 0.05},
            "Fluids": {"L": 5.0, "liters": 0.35},
            "Synthetics": {"pcs": 0.15, "kg": 0.3},
        },
    },
}

CATEGORY_ALIASES = {
    "Synthetic Materials": "Synthetics",
}

PROJECT_KEYWORDS = [
    ("Waterproofing", ("waterproof", "deckseal", "radmyx", "vandex", "sealant", "membrane", "leak", "tank lining", "roof deck", "moisture")),
    ("Painting / Finishing", ("paint", "painting", "latex", "primer", "boysen", "coating", "finish")),
    ("Foundation / Footing", ("foundation", "footing", "slab", "concrete pour", "concrete mix", "buhos")),
    ("Masonry / Blockwork", ("masonry", "chb", "block", "concrete wall", "plaster", "hollow block")),
    ("Flooring / Tiling", ("floor", "tile", "tiling", "screed", "leveling")),
    ("Roofing", ("roof", "roofing", "truss", "flashing")),
    ("Plumbing Rough-In", ("plumb", "pipe", "pvc", "drain")),
    ("Electrical Rough-In", ("electr", "conduit", "wire", "wiring")),
    ("Road / Pavement", ("road", "pavement", "asphalt", "driveway", "pathway")),
    ("Structural Framing", ("structural", "framing", "beam", "column", "rebar", "steel")),
]

PROJECT_EXCLUSIONS = {
    "Waterproofing": ("latex", "paint"),
    "Painting / Finishing": ("waterproof", "radmyx", "deckseal", "optimastic", "vandex", "bentonite", "voltex"),
    "Foundation / Footing": ("latex", "paint", "deckseal", "optimastic"),
    "Flooring / Tiling": ("latex", "paint"),
}

_PREFIX_KEYWORDS = ("waterproof", "plumb", "electr", "renovat")

RVTI_DOMAIN_TERMS = tuple(
    kw for _, kws in PROJECT_KEYWORDS for kw in kws
) + ("cement", "gravel", "sand", "epoxy", "aggregate", "building", "warehouse", "renovation", "construction")


def _contains_term(lower_text, term):
    """Match whole words/phrases cleanly while supporting construction verb/noun stems."""
    escaped = re.escape(term)
    if term.startswith(_PREFIX_KEYWORDS) or len(term) >= 8:
        return bool(re.search(r"\b" + escaped, lower_text))
    return bool(re.search(r"\b" + escaped + r"(?:s|ing)?\b", lower_text))


def _normalize_category(category):
    """Map legacy category labels (e.g. 'Synthetic Materials') to catalog name ('Synthetics')."""
    return CATEGORY_ALIASES.get(category, category)


def parse_project_prompt(description):
    """
    Parse free-text scope/prompt strings (e.g. '6 meter x 6 meter chicken coop' or
    '50 sq.m roof deck waterproofing') into structured dimensions and inferred type.
    """
    text = (description or "").strip()
    lower = text.lower()

    parsed = {
        "area_sqm": 0.0,
        "volume_cum": 0.0,
        "length_m": 0.0,
        "inferred_type": None,
        "domain_warning": "",
    }
    if not text:
        return parsed

    # 1. Check 3D dimensions (e.g. 6m x 6m x 0.2m)
    m3d = re.search(
        r"(\d+(?:\.\d+)?)\s*(?:m|meter|meters)?\s*[x×*]\s*(\d+(?:\.\d+)?)\s*(?:m|meter|meters)?\s*[x×*]\s*(\d+(?:\.\d+)?)\s*(?:m|meter|meters)?",
        lower,
    )
    if m3d:
        l_val, w_val, h_val = float(m3d.group(1)), float(m3d.group(2)), float(m3d.group(3))
        parsed["length_m"] = round(l_val, 2)
        parsed["area_sqm"] = round(l_val * w_val, 2)
        parsed["volume_cum"] = round(l_val * w_val * h_val, 2)
    else:
        # 2. Check 2D dimensions (e.g. '6 meter x 6 meter' -> 36.0 sq.m)
        m2d = re.search(
            r"(\d+(?:\.\d+)?)\s*(?:m|meter|meters)?\s*[x×*]\s*(\d+(?:\.\d+)?)\s*(?:m|meter|meters)?",
            lower,
        )
        if m2d:
            parsed["area_sqm"] = round(float(m2d.group(1)) * float(m2d.group(2)), 2)

    # 3. Check explicit units if not already populated
    if not parsed["volume_cum"]:
        mv = re.search(r"(\d+(?:\.\d+)?)\s*(?:cu\.?\s*m|cum|cubic\s*meters?|m3|m³)", lower)
        if mv:
            parsed["volume_cum"] = round(float(mv.group(1)), 2)

    if not parsed["area_sqm"]:
        ma = re.search(r"(\d+(?:\.\d+)?)\s*(?:sq\.?\s*m|sqm|square\s*meters?|m2|m²)", lower)
        if ma:
            parsed["area_sqm"] = round(float(ma.group(1)), 2)

    if not parsed["length_m"]:
        ml = re.search(r"(\d+(?:\.\d+)?)\s*(?:linear\s*m|meters?|m\b)", lower)
        if ml and not parsed["area_sqm"] and not parsed["volume_cum"]:
            parsed["length_m"] = round(float(ml.group(1)), 2)

    # 4. Infer project type using word-boundary construction keywords
    for proj_type, keywords in PROJECT_KEYWORDS:
        if any(_contains_term(lower, kw) for kw in keywords):
            parsed["inferred_type"] = proj_type
            break

    # 5. Flag prompts outside RVTI's construction chemical / material domain
    if not any(_contains_term(lower, term) for term in RVTI_DOMAIN_TERMS):
        parsed["domain_warning"] = (
            "Scope '{0}' does not mention RVTI construction chemical applications "
            "(waterproofing, coatings, epoxies, or concrete). Review/edit line quantities "
            "or reject before approval."
        ).format(text[:80])
        if not parsed["inferred_type"]:
            parsed["inferred_type"] = "General Construction"

    return parsed


def _resolve_primary_dimension(doc):
    """Resolve primary dimension cleanly without treating 2D area directly as cubic meters."""
    project_type = doc.get("project_type", "General Construction")
    ratios = PROJECT_MATERIAL_RATIOS.get(project_type, PROJECT_MATERIAL_RATIOS["General Construction"])
    primary_unit = ratios.get("primary_unit", "area_sqm")

    value = to_float(doc.get(primary_unit))
    if value > 0:
        return value, ""

    prompt_info = parse_project_prompt(doc.get("project_description", ""))
    p_val = to_float(prompt_info.get(primary_unit))
    if p_val > 0:
        return p_val, ""

    area = to_float(doc.get("area_sqm")) or to_float(prompt_info.get("area_sqm"))
    volume = to_float(doc.get("volume_cum")) or to_float(prompt_info.get("volume_cum"))
    length = to_float(doc.get("length_m")) or to_float(prompt_info.get("length_m"))

    if primary_unit == "volume_cum":
        if area > 0:
            est_vol = round(area * DEFAULT_SLAB_THICKNESS_M, 2)
            return est_vol, (
                f"No concrete depth/volume specified; estimated {est_vol} m³ from "
                f"{area} sq.m × {DEFAULT_SLAB_THICKNESS_M}m slab thickness."
            )
        if length > 0:
            return 1.0, "Foundation projects need volume (m³) or area (m²); defaulted to 1.0 m³."
        return 1.0, ""

    if primary_unit == "area_sqm":
        for val in (area, volume, length):
            if val > 0:
                return val, ""
        return 1.0, ""

    for val in (length, area, volume):
        if val > 0:
            return val, ""
    return 1.0, ""


def _get_primary_dimension(doc):
    """
    Determine the primary dimensional value from the recommendation document.
    Checks explicit numeric fields first, then parses project_description, then defaults to 1.0.
    """
    value, _ = _resolve_primary_dimension(doc)
    return value


def _get_matching_items(category_filter=None):
    """
    Fetch all RVTI Items from the database, optionally filtered by category.
    Returns a list of dicts with item_code, item_name, category, unit,
    unit_price, standard_cost, moving_avg_cost, current_stock, reorder_level, warehouse.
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
            "standard_cost",
            "moving_avg_cost",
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

    excluded_terms = PROJECT_EXCLUSIONS.get(project_type, ())
    suggestions = []

    for item in items:
        raw_cat = item.get("category", "")
        cat = _normalize_category(raw_cat)
        unit = item.get("unit", "")
        name_lower = (item.get("item_name") or "").lower()

        # Skip if this category isn't relevant to the project type
        if cat not in category_ratios:
            continue

        # Skip mismatched products in broad categories (e.g. latex paint inside Waterproofing)
        if excluded_terms and any(_contains_term(name_lower, term) for term in excluded_terms):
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
    require_ai_role(
        HITL_REVIEW_ROLES,
        message=_("Only Head of Purchasing, Warehousing Officer, or RVTI Admin can generate AI recommendations."),
        frappe_mod=frappe,
    )
    start_time = time.time()

    doc = frappe.get_doc("RVTI AI Recommendation", recommendation_id)

    if doc.status not in ("Draft", "Pending Review"):
        frappe.throw(_("Cannot generate suggestions for a recommendation in status '{0}'.").format(doc.status))

    project_type = doc.project_type
    if not project_type:
        frappe.throw(_("Please select a Project Type before generating suggestions."))

    prompt_info = parse_project_prompt(getattr(doc, "project_description", ""))
    if project_type == "Custom" and prompt_info.get("inferred_type"):
        project_type = prompt_info["inferred_type"]
        doc.project_type = project_type

    # Persist parsed dimensions onto the doc when fields are blank
    if not (doc.get("volume_cum") or doc.get("area_sqm") or doc.get("length_m")):
        for dim_field in ("area_sqm", "volume_cum", "length_m"):
            if prompt_info.get(dim_field, 0) > 0:
                setattr(doc, dim_field, prompt_info[dim_field])

    # Get dimensional parameter cleanly without mixing area and volume
    dimension_value, dim_note = _resolve_primary_dimension(doc)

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
    confidence = _calculate_confidence(suggestions, total_categories)
    if prompt_info.get("domain_warning"):
        confidence = min(confidence, 40.0)
    doc.ai_confidence = confidence

    # Set metadata
    elapsed_ms = int((time.time() - start_time) * 1000)
    doc.ai_generation_time_ms = elapsed_ms
    doc.ai_model_version = "rvti-recommender-v2"
    doc.status = "Pending Review"

    # Run low-stock alert check
    from inventory_app.ai.low_stock_alert import check_low_stock_for_recommendation
    low_stock_warnings = check_low_stock_for_recommendation(doc)
    notes = []
    if prompt_info.get("domain_warning"):
        notes.append("ℹ️ " + prompt_info["domain_warning"])
    if dim_note:
        notes.append("ℹ️ " + dim_note)
    notes.extend(low_stock_warnings or [])
    doc.low_stock_alerts = "\n".join(notes)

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
        "parsed_dimension": dimension_value,
        "domain_warning": prompt_info.get("domain_warning", ""),
        "dimension_warning": dim_note,
    }


@frappe.whitelist()
def generate_restock_recommendation():
    """
    Create a Pending Review HITL recommendation specifically for low-stock items
    that need replenishment (aligned with UC-03 / UC-04 Restock & PO Advisor).
    """
    require_ai_role(
        HITL_REVIEW_ROLES,
        message=_("Only Head of Purchasing, Warehousing Officer, or RVTI Admin can generate AI restock plans."),
        frappe_mod=frappe,
    )
    start_time = time.time()
    from inventory_app.ai.low_stock_alert import get_low_stock_items, check_low_stock_for_recommendation
    from inventory_app.ai.duplicate_po_detector import check_duplicate_po_for_recommendation

    alerts_res = get_low_stock_items()
    low_items = (
        list(alerts_res.get("critical", []))
        + list(alerts_res.get("warning", []))
        + list(alerts_res.get("notice", []))
    )

    if not low_items:
        return {
            "status": "empty",
            "message": _("All inventory items are currently above reorder levels. No restock PO needed."),
        }

    # Fetch catalog costs/prices for procurement cost estimation
    catalog = {it["item_code"]: it for it in _get_matching_items()}

    doc = frappe.new_doc("RVTI AI Recommendation")
    doc.naming_series = "RVTI-AIR-.YYYY.-.####"
    doc.project_type = RESTOCK_PROJECT_TYPE
    doc.project_description = (
        "AI Reorder Plan — {0} item(s) at or below reorder threshold".format(len(low_items))
    )
    doc.status = "Pending Review"
    doc.ai_model_version = "rvti-restock-v1"
    doc.items = []

    for alert in low_items:
        code = alert["item_code"]
        unit = alert.get("unit", "")
        current_stock = to_float(alert.get("current_stock"))
        reorder_level = to_float(alert.get("reorder_level"))
        min_order = 1.0 if unit in ("tons", "m³", "m3") else 5.0
        order_qty = max(min_order, round((reorder_level * 2) - current_stock, 2))
        cat_item = catalog.get(code, {})
        # Procurement restock uses warehouse cost (moving avg / standard cost), falling back to price if unset
        unit_cost = (
            to_float(cat_item.get("moving_avg_cost"))
            or to_float(cat_item.get("standard_cost"))
            or to_float(cat_item.get("unit_price"))
        )
        stock_status = "Shortage" if current_stock <= 0 else "Partial"

        doc.append("items", {
            "item": code,
            "item_name": alert.get("item_name", ""),
            "category": alert.get("category", ""),
            "suggested_qty": order_qty,
            "approved_qty": order_qty,
            "unit": unit,
            "current_stock": current_stock,
            "warehouse": alert.get("warehouse", ""),
            "stock_status": stock_status,
            "shortage_qty": order_qty,
            "unit_price": unit_cost,
            "estimated_cost": round(order_qty * unit_cost, 2),
            "source": "AI Suggested",
        })

    doc.ai_confidence = 95.0
    doc.ai_generation_time_ms = int((time.time() - start_time) * 1000)

    low_warnings = check_low_stock_for_recommendation(doc)
    doc.low_stock_alerts = "\n".join(low_warnings) if low_warnings else ""

    dup_result = check_duplicate_po_for_recommendation(doc)
    if dup_result.get("has_duplicates"):
        doc.duplicate_po_warning = 1
        doc.duplicate_po_details = dup_result.get("details", "")
    else:
        doc.duplicate_po_warning = 0
        doc.duplicate_po_details = ""

    doc.insert(ignore_permissions=True)
    frappe.db.commit()

    return {
        "status": "success",
        "recommendation_id": doc.name,
        "total_items": len(doc.items),
        "has_duplicate_po": bool(getattr(doc, "duplicate_po_warning", 0)),
        "generation_time_ms": doc.ai_generation_time_ms,
    }


@frappe.whitelist()
def get_project_types():
    """Return the list of supported project types and their descriptions."""
    require_ai_role(
        AI_READ_ROLES,
        message=_("Please log in with an assigned RVTI role to view project types."),
        frappe_mod=frappe,
    )
    return [
        {"type": k, "description": v["description"], "primary_unit": v["primary_unit"]}
        for k, v in PROJECT_MATERIAL_RATIOS.items()
    ]


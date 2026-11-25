"""
RVTI Duplicate Purchase Order Detector
=======================================
Advisory module that scans recent purchase orders (last 14 days) to detect
potential duplicates before a new order is placed.

This helps prevent the common RVTI problem of double-ordering the same
materials from the same supplier due to manual tracking errors.
"""

import frappe
from frappe import _
from datetime import timedelta


LOOKBACK_DAYS = 14


def check_duplicate_po_for_recommendation(recommendation_doc):
    """
    Check if items in an AI recommendation overlap with recently created
    purchase orders or stock entries of type 'Receipt'.

    Args:
        recommendation_doc: RVTI AI Recommendation document object.

    Returns:
        dict with:
          - has_duplicates (bool)
          - details (str): Human-readable warning text
          - matches (list): List of matching recent entries
    """
    if not recommendation_doc.items:
        return {"has_duplicates": False, "details": "", "matches": []}

    # Collect item codes from the recommendation
    rec_items = set()
    for row in recommendation_doc.items:
        item_code = row.item if isinstance(row.item, str) else getattr(row, "item", None)
        if item_code:
            rec_items.add(item_code)

    if not rec_items:
        return {"has_duplicates": False, "details": "", "matches": []}

    cutoff_date = frappe.utils.add_days(frappe.utils.today(), -LOOKBACK_DAYS)

    # Search recent stock entries of type 'Receipt' / 'Material Receipt' for overlapping items
    recent_entries = frappe.get_all(
        "RVTI Stock Entry",
        filters={
            "entry_type": ["in", ["Receipt", "Material Receipt"]],
            "posting_date": [">=", cutoff_date],
        },
        fields=["name", "posting_date", "supplier", "status"],
    )

    matches = []

    for entry in recent_entries:
        entry_items = frappe.get_all(
            "RVTI Stock Entry Item",
            filters={"parent": entry["name"]},
            fields=["item", "item_name", "qty", "unit"],
        )

        overlapping = []
        for ei in entry_items:
            if ei.get("item") in rec_items:
                overlapping.append(ei)

        if overlapping:
            matches.append({
                "entry_name": entry["name"],
                "posting_date": str(entry.get("posting_date", "")),
                "supplier": entry.get("supplier", ""),
                "status": entry.get("status", ""),
                "overlapping_items": [
                    {
                        "item": oi["item"],
                        "item_name": oi.get("item_name", ""),
                        "qty": oi.get("qty", 0),
                        "unit": oi.get("unit", ""),
                    }
                    for oi in overlapping
                ],
            })

    if not matches:
        return {"has_duplicates": False, "details": "", "matches": []}

    # Build human-readable warning
    lines = [
        "⚠️ DUPLICATE ORDER WARNING: The following items were already received within the last {0} days:".format(
            LOOKBACK_DAYS
        ),
        "",
    ]
    for m in matches:
        lines.append(
            "• Entry {entry_name} (Date: {posting_date}, Supplier: {supplier}):".format(**m)
        )
        for oi in m["overlapping_items"]:
            lines.append(
                "    - {item_name} ({item}): {qty} {unit}".format(**oi)
            )
    lines.append("")
    lines.append("Please verify these are not duplicate orders before approving.")

    return {
        "has_duplicates": True,
        "details": "\n".join(lines),
        "matches": matches,
    }


@frappe.whitelist()
def check_duplicate_po(items_json):
    """
    Standalone whitelist API for checking duplicate POs.

    Can be called from the frontend for any arbitrary list of items
    (e.g., when manually creating a purchase order).

    Args:
        items_json: JSON string of item codes, e.g. '["ITEM-001", "ITEM-002"]'

    Returns:
        dict with has_duplicates, details, and matches.
    """
    import json

    if isinstance(items_json, str):
        item_codes = json.loads(items_json)
    else:
        item_codes = items_json

    if not item_codes:
        return {"has_duplicates": False, "details": "", "matches": []}

    cutoff_date = frappe.utils.add_days(frappe.utils.today(), -LOOKBACK_DAYS)

    recent_entries = frappe.get_all(
        "RVTI Stock Entry",
        filters={
            "entry_type": ["in", ["Receipt", "Material Receipt"]],
            "posting_date": [">=", cutoff_date],
        },
        fields=["name", "posting_date", "supplier", "status"],
    )

    item_set = set(item_codes)
    matches = []

    for entry in recent_entries:
        entry_items = frappe.get_all(
            "RVTI Stock Entry Item",
            filters={"parent": entry["name"]},
            fields=["item", "item_name", "qty", "unit"],
        )

        overlapping = [ei for ei in entry_items if ei.get("item") in item_set]

        if overlapping:
            matches.append({
                "entry_name": entry["name"],
                "posting_date": str(entry.get("posting_date", "")),
                "supplier": entry.get("supplier", ""),
                "overlapping_items": [
                    {"item": oi["item"], "item_name": oi.get("item_name", ""), "qty": oi.get("qty", 0)}
                    for oi in overlapping
                ],
            })

    has_dups = len(matches) > 0
    details = ""
    if has_dups:
        details = "{0} recent receipt(s) contain items matching your order. Review before proceeding.".format(
            len(matches)
        )

    return {"has_duplicates": has_dups, "details": details, "matches": matches}


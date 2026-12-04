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

from inventory_app.ai import HITL_REVIEW_ROLES, require_ai_role


LOOKBACK_DAYS = 14


def _collect_duplicate_matches(item_set, cutoff_date):
    """
    Scan both active/recent RVTI Purchase Orders and recent RVTI Stock Entries
    (Receipt / Material Receipt) within the lookback window for overlapping items.
    """
    matches = []

    # 1. Check recent RVTI Purchase Orders (Draft / Pending Approval / Issued / Completed)
    try:
        recent_pos = frappe.get_all(
            "RVTI Purchase Order",
            filters={
                "status": ["in", ["Draft", "Pending Approval", "Issued", "Completed"]],
                "order_date": [">=", cutoff_date],
            },
            fields=["name", "order_date", "supplier", "status"],
        ) or []
    except Exception:
        recent_pos = []

    for po in recent_pos:
        try:
            po_items = frappe.get_all(
                "RVTI Purchase Order Item",
                filters={"parent": po["name"]},
                fields=["item", "item_name", "qty", "unit"],
            ) or []
        except Exception:
            po_items = []

        overlapping = [pi for pi in po_items if pi.get("item") in item_set]
        if overlapping:
            matches.append({
                "source_doctype": "RVTI Purchase Order",
                "entry_name": po["name"],
                "posting_date": str(po.get("order_date", "")),
                "supplier": po.get("supplier", ""),
                "status": po.get("status", ""),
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

    # 2. Check recent submitted stock entries of type 'Receipt' / 'Material Receipt'
    try:
        recent_entries = frappe.get_all(
            "RVTI Stock Entry",
            filters={
                "entry_type": ["in", ["Receipt", "Material Receipt"]],
                "posting_date": [">=", cutoff_date],
            },
            fields=["name", "posting_date", "supplier", "status"],
        ) or []
    except Exception:
        recent_entries = []

    for entry in recent_entries:
        if entry.get("status") not in ("Submitted", "Completed", None, ""):
            continue
        try:
            entry_items = frappe.get_all(
                "RVTI Stock Entry Item",
                filters={"parent": entry["name"]},
                fields=["item", "item_name", "qty", "unit"],
            ) or []
        except Exception:
            entry_items = []

        overlapping = [ei for ei in entry_items if ei.get("item") in item_set]
        if overlapping:
            matches.append({
                "source_doctype": "RVTI Stock Entry",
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

    return matches


def check_duplicate_po_for_recommendation(recommendation_doc):
    """
    Check if items in an AI recommendation overlap with recently created
    purchase orders or stock entries of type 'Receipt' / 'Material Receipt'.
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
    matches = _collect_duplicate_matches(rec_items, cutoff_date)

    if not matches:
        return {"has_duplicates": False, "details": "", "matches": []}

    # Build human-readable warning
    lines = [
        "⚠️ DUPLICATE ORDER WARNING: The following items appear in recent POs or receipts within the last {0} days:".format(
            LOOKBACK_DAYS
        ),
        "",
    ]
    for m in matches:
        label = "PO" if m.get("source_doctype") == "RVTI Purchase Order" else "Entry"
        lines.append(
            "• {label} {entry_name} (Date: {posting_date}, Supplier: {supplier}, Status: {status}):".format(
                label=label, **m
            )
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
    """
    import json

    require_ai_role(
        HITL_REVIEW_ROLES,
        message=_("Only Head of Purchasing, Warehousing Officer, or RVTI Admin can run duplicate PO checks."),
        frappe_mod=frappe,
    )

    if isinstance(items_json, str):
        item_codes = json.loads(items_json)
    else:
        item_codes = items_json

    if not item_codes:
        return {"has_duplicates": False, "details": "", "matches": []}

    cutoff_date = frappe.utils.add_days(frappe.utils.today(), -LOOKBACK_DAYS)
    matches = _collect_duplicate_matches(set(item_codes), cutoff_date)

    has_dups = len(matches) > 0
    details = ""
    if has_dups:
        details = "{0} recent purchase order/receipt(s) contain matching items ({1}). Review before proceeding.".format(
            len(matches),
            ", ".join(m["entry_name"] for m in matches[:3]),
        )

    return {"has_duplicates": has_dups, "details": details, "matches": matches}


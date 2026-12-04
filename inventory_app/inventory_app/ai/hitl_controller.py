"""
RVTI Human-in-the-Loop (HITL) Controller
=========================================
Manages the approval lifecycle for AI-generated material recommendations.

Key principle: AI suggestions are NEVER auto-executed. They always require
explicit human review, editing, and approval before any stock movement
or purchase order is created.

Lifecycle:
  Draft → Pending Review → Approved / Partially Approved / Rejected → Executed
"""

import frappe
from frappe import _
from frappe.utils import now_datetime

from inventory_app.ai import HITL_REVIEW_ROLES, require_ai_role, to_float


def _require_hitl_reviewer():
    """Enforce UC-03/UC-04 role restriction on HITL approval, rejection, and edits."""
    require_ai_role(
        HITL_REVIEW_ROLES,
        message=_("Only Head of Purchasing, Warehousing Officer, or RVTI Admin can modify or approve AI recommendations."),
        frappe_mod=frappe,
    )


@frappe.whitelist()
def approve_recommendation(recommendation_id, reviewer_remarks=""):
    """
    Approve a Pending Review recommendation and execute it.

    Execution means:
    1. For Project BOM recommendations with status "Sufficient" or "Partial" -> create a Draft Stock Entry (Material Issue).
    2. For Inventory Restock recommendations or Shortage/Partial items -> build PO replenishment summary.
    """
    _require_hitl_reviewer()
    doc = frappe.get_doc("RVTI AI Recommendation", recommendation_id)

    if doc.status not in ("Pending Review",):
        frappe.throw(
            _("Only recommendations in 'Pending Review' status can be approved. Current status: {0}").format(
                doc.status
            )
        )

    if not doc.items or len(doc.items) == 0:
        frappe.throw(_("Cannot approve an empty recommendation. Generate suggestions first."))

    # Reject negative quantities; allow 0 so reviewers can skip unwanted items
    for row in doc.items:
        qty = to_float(row.approved_qty)
        if qty < 0:
            frappe.throw(
                _("Item '{0}' cannot have a negative approved quantity.").format(
                    row.item_name or row.item
                )
            )

    active_items = [row for row in doc.items if to_float(row.approved_qty) > 0]
    if not active_items:
        frappe.throw(
            _("Cannot approve when all items have 0 quantity. Keep at least one item or reject this recommendation.")
        )

    # Determine if fully or partially approved (including skipped lines set to 0)
    has_edits = any(
        to_float(row.approved_qty) != to_float(row.suggested_qty) or row.source == "User Edited"
        for row in doc.items
    )
    status = "Partially Approved" if has_edits else "Approved"
    is_restock = getattr(doc, "project_type", "") == "Inventory Restock"

    # Create stock entries only for active project material allocations (not restock orders)
    stock_entry = None
    items_for_dispatch = (
        []
        if is_restock
        else [
            row for row in active_items
            if row.stock_status in ("Sufficient", "Partial") and to_float(row.approved_qty) > 0
        ]
    )

    if items_for_dispatch:
        stock_entry = _create_dispatch_entry(doc, items_for_dispatch)

    # Collect items that need purchase orders
    if is_restock:
        items_for_po = active_items
    else:
        items_for_po = [
            row for row in active_items
            if row.stock_status in ("Shortage", "Partial") and to_float(row.shortage_qty) > 0
        ]

    po_summary = []
    for row in items_for_po:
        order_qty = to_float(row.approved_qty) if is_restock else to_float(row.shortage_qty)
        unit_cost = to_float(row.unit_price)
        po_summary.append({
            "item": row.item,
            "item_name": row.item_name,
            "shortage_qty": order_qty,
            "unit": row.unit,
            "unit_price": unit_cost,
            "estimated_cost": round(order_qty * unit_cost, 2),
        })

    # Update recommendation document
    doc.status = status
    doc.reviewed_by = frappe.session.user
    doc.review_date = now_datetime()
    doc.review_remarks = reviewer_remarks
    doc.save(ignore_permissions=True)
    frappe.db.commit()

    return {
        "status": "success",
        "recommendation_status": status,
        "stock_entry": stock_entry.name if stock_entry else None,
        "items_dispatched": len(stock_entry.items) if stock_entry else 0,
        "items_needing_po": len(items_for_po),
        "po_summary": po_summary,
        "message": (
            _("Restock recommendation {0}. {1} item(s) ready for Purchase Order.").format(
                status.lower(), len(items_for_po)
            )
            if is_restock
            else _("Recommendation {0}. {1} items allocated from stock, {2} items flagged for purchase.").format(
                status.lower(),
                len(items_for_dispatch),
                len(items_for_po),
            )
        ),
    }


@frappe.whitelist()
def reject_recommendation(recommendation_id, reason=""):
    """
    Reject a recommendation. No stock movements are created.
    """
    _require_hitl_reviewer()
    doc = frappe.get_doc("RVTI AI Recommendation", recommendation_id)

    if doc.status not in ("Pending Review",):
        frappe.throw(
            _("Only recommendations in 'Pending Review' status can be rejected. Current status: {0}").format(
                doc.status
            )
        )

    doc.status = "Rejected"
    doc.reviewed_by = frappe.session.user
    doc.review_date = now_datetime()
    doc.review_remarks = reason or "Rejected by reviewer."
    doc.save(ignore_permissions=True)
    frappe.db.commit()

    return {
        "status": "success",
        "message": _("Recommendation rejected."),
    }


@frappe.whitelist()
def update_recommendation_item(recommendation_id, item_idx, approved_qty):
    """
    Update the approved quantity for a single line item in a recommendation.
    Marks the item source as "User Edited" to distinguish from AI-suggested values.

    Args:
        recommendation_id: Name of the RVTI AI Recommendation document.
        item_idx: 1-based index of the child row.
        approved_qty: New approved quantity set by the human reviewer.

    Returns:
        dict with updated item summary.
    """
    _require_hitl_reviewer()
    doc = frappe.get_doc("RVTI AI Recommendation", recommendation_id)

    if doc.status not in ("Draft", "Pending Review"):
        frappe.throw(_("Cannot edit items in a recommendation with status '{0}'.").format(doc.status))

    item_idx = int(item_idx)
    approved_qty = float(approved_qty)
    if approved_qty < 0:
        frappe.throw(_("Approved quantity cannot be negative."))

    if item_idx < 1 or item_idx > len(doc.items):
        frappe.throw(_("Invalid item index {0}.").format(item_idx))

    row = doc.items[item_idx - 1]
    row.approved_qty = approved_qty
    row.source = "User Edited"
    row.estimated_cost = round(approved_qty * (row.unit_price or 0), 2)

    # Recalculate stock status based on new qty
    current_stock = row.current_stock or 0
    if current_stock >= approved_qty:
        row.stock_status = "Sufficient"
        row.shortage_qty = 0
    elif current_stock > 0:
        row.stock_status = "Partial"
        row.shortage_qty = round(approved_qty - current_stock, 2)
    else:
        row.stock_status = "Shortage"
        row.shortage_qty = approved_qty

    doc.save(ignore_permissions=True)
    frappe.db.commit()

    return {
        "status": "success",
        "item": row.item,
        "approved_qty": row.approved_qty,
        "stock_status": row.stock_status,
        "shortage_qty": row.shortage_qty,
        "estimated_cost": row.estimated_cost,
    }


def _create_dispatch_entry(recommendation_doc, items_for_dispatch):
    """
    Create an RVTI Stock Entry of type 'Material Issue' for the approved items.
    Links back to the AI Recommendation as a reference document.

    Returns None when no items have positive dispatchable stock.
    """
    dispatch_rows = []
    total_qty = 0.0
    total_value = 0.0

    for row in items_for_dispatch:
        # Dispatch the lesser of approved_qty and current_stock
        requested = to_float(row.approved_qty) if to_float(row.approved_qty) > 0 else to_float(row.suggested_qty)
        dispatch_qty = min(requested, to_float(row.current_stock))
        if dispatch_qty <= 0:
            continue

        unit_price = to_float(row.unit_price)
        line_val = round(dispatch_qty * unit_price, 2)
        dispatch_rows.append({
            "item": row.item,
            "item_name": row.item_name,
            "qty": dispatch_qty,
            "unit": row.unit,
            "from_warehouse": row.warehouse or "Main Warehouse",
            "rate": to_float(getattr(row, "moving_avg_cost", None) or getattr(row, "standard_cost", None) or unit_price),
            "unit_price": unit_price,
            "total_value": line_val,
        })
        total_qty += dispatch_qty
        total_value += line_val

    if not dispatch_rows:
        return None

    stock_entry = frappe.new_doc("RVTI Stock Entry")
    stock_entry.naming_series = "RVTI-SE-.YYYY.-.####"
    stock_entry.entry_type = "Material Issue"
    stock_entry.posting_date = frappe.utils.today()
    stock_entry.reference_doc = recommendation_doc.name
    stock_entry.remarks = "Auto-generated from AI Recommendation {0}".format(recommendation_doc.name)
    stock_entry.status = "Draft"

    for entry_row in dispatch_rows:
        stock_entry.append("items", entry_row)

    stock_entry.total_qty = total_qty
    stock_entry.total_value = round(total_value, 2)
    stock_entry.insert(ignore_permissions=True)
    frappe.db.commit()

    return stock_entry


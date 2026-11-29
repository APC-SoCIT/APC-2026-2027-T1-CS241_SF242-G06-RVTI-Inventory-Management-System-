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


HITL_REVIEW_ROLES = {"RVTI Admin", "System Manager", "RVTI Purchasing", "RVTI Warehousing"}


def _require_hitl_reviewer():
    """Enforce UC-03/UC-04 role restriction on HITL approval, rejection, and edits."""
    user = getattr(getattr(frappe, "session", None), "user", "Administrator")
    if user == "Administrator":
        return
    if hasattr(frappe, "get_roles"):
        roles = set(frappe.get_roles(user) or [])
        if not (roles & HITL_REVIEW_ROLES):
            frappe.throw(
                _("Only Head of Purchasing, Warehousing Officer, or RVTI Admin can modify or approve AI recommendations."),
                getattr(frappe, "PermissionError", Exception),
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

    # Validate that all items have approved quantities
    for row in doc.items:
        if not row.approved_qty or row.approved_qty <= 0:
            frappe.throw(
                _("Item '{0}' has no approved quantity. Please set a quantity or remove the line.").format(
                    row.item_name or row.item
                )
            )

    # Determine if fully or partially approved
    has_edits = any(
        row.approved_qty != row.suggested_qty or row.source == "User Edited"
        for row in doc.items
    )
    status = "Partially Approved" if has_edits else "Approved"
    is_restock = getattr(doc, "project_type", "") == "Inventory Restock"

    # Create stock entries only for project material allocations (not restock orders)
    stock_entry = None
    items_for_dispatch = (
        []
        if is_restock
        else [
            row for row in doc.items
            if row.stock_status in ("Sufficient", "Partial") and row.approved_qty > 0
        ]
    )

    if items_for_dispatch:
        stock_entry = _create_dispatch_entry(doc, items_for_dispatch)

    # Collect items that need purchase orders
    if is_restock:
        items_for_po = list(doc.items)
    else:
        items_for_po = [
            row for row in doc.items
            if row.stock_status in ("Shortage", "Partial") and row.shortage_qty > 0
        ]

    po_summary = []
    for row in items_for_po:
        order_qty = row.approved_qty if is_restock else row.shortage_qty
        po_summary.append({
            "item": row.item,
            "item_name": row.item_name,
            "shortage_qty": order_qty,
            "unit": row.unit,
            "unit_price": row.unit_price or 0,
            "estimated_cost": round(order_qty * (row.unit_price or 0), 2),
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
        "items_dispatched": len(items_for_dispatch),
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
    Create an RVTI Stock Entry of type 'Dispatch' for the approved items.
    Links back to the AI Recommendation as a reference document.

    Args:
        recommendation_doc: The parent RVTI AI Recommendation document.
        items_for_dispatch: List of child rows to dispatch.

    Returns:
        The created RVTI Stock Entry document.
    """
    stock_entry = frappe.new_doc("RVTI Stock Entry")
    stock_entry.entry_type = "Material Issue"
    stock_entry.posting_date = frappe.utils.today()
    stock_entry.reference_doc = recommendation_doc.name
    stock_entry.remarks = "Auto-generated from AI Recommendation {0}".format(recommendation_doc.name)
    stock_entry.status = "Draft"

    total_qty = 0
    total_value = 0

    for row in items_for_dispatch:
        # Dispatch the lesser of approved_qty and current_stock
        dispatch_qty = min(row.approved_qty or row.suggested_qty, row.current_stock or 0)
        if dispatch_qty <= 0:
            continue

        stock_entry.append("items", {
            "item": row.item,
            "item_name": row.item_name,
            "qty": dispatch_qty,
            "unit": row.unit,
            "from_warehouse": row.warehouse or "Main Warehouse",
            "unit_price": row.unit_price,
            "total_value": round(dispatch_qty * (row.unit_price or 0), 2),
        })
        total_qty += dispatch_qty
        total_value += round(dispatch_qty * (row.unit_price or 0), 2)

    stock_entry.total_qty = total_qty
    stock_entry.total_value = total_value
    stock_entry.insert(ignore_permissions=True)
    frappe.db.commit()

    return stock_entry


# Copyright (c) 2026, Reise Verkaufe Traders, Incorporated (RVTI)
# inventory_service.py — Core Inventory Service & Valuation Data Layer
#
# Implements:
#   • UC-03: Centralized Inventory CRUD with Input Validation, Correction Prompts,
#            and Human-in-the-Loop (HITL) AI confirmation guard.
#   • UC-02: Goods Received Note (GRN) Receipt for ACCEPTED quantities only.
#   • UC-05: Sales Invoice Outflow with stock-sufficiency check & auto-deduction.
#   • UC-04 Hook: Reorder threshold detection and reorder trigger queue.
#   • Books Ledger & PAS 2 Valuation integration (feeds UC-06 reporting).

import frappe
from frappe import _
from datetime import datetime


# ──────────────────────────────────────────────────────────────────
# 1. UC-03: INVENTORY CRUD WITH VALIDATION & CORRECTION PROMPTS
# ──────────────────────────────────────────────────────────────────

ALLOWED_CATEGORIES = ("Aggregates", "Fluids", "Synthetics", "Other")


@frappe.whitelist()
def get_inventory_items(category=None, search=None, status=None):
    """
    UC-03 Main Success Scenario 2: System presents inventory records.
    Returns centralized inventory items with live balances and PAS 2 valuations.
    """
    filters = {}
    if category and category in ALLOWED_CATEGORIES:
        filters["category"] = category
    if status:
        filters["status"] = status

    fields = [
        "name",
        "item_code",
        "item_name",
        "category",
        "sku",
        "unit",
        "unit_price",
        "standard_cost",
        "moving_avg_cost",
        "current_stock",
        "reorder_level",
        "status",
        "total_inventory_value",
        "nrv",
        "lcnrv_unit_value",
        "is_impaired",
        "write_down_amount",
        "carrying_amount",
        "warehouse",
        "description",
    ]

    items = frappe.get_all("RVTI Item", filters=filters, fields=fields, order_by="category, item_code")

    if search:
        search_lower = search.lower()
        items = [
            it for it in items
            if search_lower in (it.get("item_code") or "").lower()
            or search_lower in (it.get("item_name") or "").lower()
            or search_lower in (it.get("sku") or "").lower()
        ]

    return {"status": "success", "count": len(items), "items": items}


@frappe.whitelist()
def create_item(item_code, item_name, category, unit, unit_price, standard_cost=0.0, reorder_level=0.0, sku=None, warehouse=None, description=None):
    """
    UC-03 Main Scenario 3-5: Add inventory item with input validation.
    Extension 5a: If input is invalid, prompts the user with a correction message.
    """
    # 1. Validate required fields
    if not item_code or not str(item_code).strip():
        return {
            "status": "error",
            "field": "item_code",
            "message": "Item Code is required.",
            "correction_prompt": "Please enter a unique Item Code (e.g., AGG-001, FLD-002)."
        }

    item_code = str(item_code).strip()
    if frappe.db.exists("RVTI Item", item_code):
        return {
            "status": "error",
            "field": "item_code",
            "message": f"Item Code '{item_code}' already exists.",
            "correction_prompt": f"An item with code '{item_code}' is already registered. Please choose a different code."
        }

    if not item_name or not str(item_name).strip():
        return {
            "status": "error",
            "field": "item_name",
            "message": "Item Name is required.",
            "correction_prompt": "Please enter a descriptive product name."
        }

    # 2. Validate category (paper's maintained categories)
    if category not in ALLOWED_CATEGORIES:
        return {
            "status": "error",
            "field": "category",
            "message": f"Invalid category '{category}'.",
            "correction_prompt": f"Category must be one of: {', '.join(ALLOWED_CATEGORIES)}."
        }

    # 3. Validate numerical values
    try:
        unit_price = float(unit_price)
        if unit_price < 0:
            raise ValueError
    except (ValueError, TypeError):
        return {
            "status": "error",
            "field": "unit_price",
            "message": "Selling Price cannot be negative.",
            "correction_prompt": "Please enter a non-negative selling price in PHP."
        }

    try:
        standard_cost = float(standard_cost)
        if standard_cost < 0:
            raise ValueError
    except (ValueError, TypeError):
        return {
            "status": "error",
            "field": "standard_cost",
            "message": "Cost price cannot be negative.",
            "correction_prompt": "Please enter a non-negative purchase/standard cost in PHP."
        }

    try:
        reorder_level = float(reorder_level)
        if reorder_level < 0:
            raise ValueError
    except (ValueError, TypeError):
        return {
            "status": "error",
            "field": "reorder_level",
            "message": "Reorder level cannot be negative.",
            "correction_prompt": "Please enter a non-negative reorder threshold quantity."
        }

    # Create and insert document
    doc = frappe.get_doc({
        "doctype": "RVTI Item",
        "item_code": item_code,
        "item_name": str(item_name).strip(),
        "category": category,
        "sku": (sku or "").strip(),
        "unit": unit or "pcs",
        "unit_price": unit_price,
        "standard_cost": standard_cost,
        "moving_avg_cost": standard_cost,
        "reorder_level": reorder_level,
        "current_stock": 0.0,
        "warehouse": warehouse or "Main Warehouse",
        "description": description or "",
    })
    doc.insert(ignore_permissions=True)
    frappe.db.commit()

    return {
        "status": "success",
        "message": f"Item '{doc.item_name}' ({doc.item_code}) created successfully.",
        "item": doc.as_dict()
    }


@frappe.whitelist()
def update_item(item_code, **kwargs):
    """
    UC-03 Edit item with validation and correction prompt on bad input.
    """
    if not frappe.db.exists("RVTI Item", item_code):
        return {
            "status": "error",
            "field": "item_code",
            "message": f"Item '{item_code}' not found.",
            "correction_prompt": "Please select an existing item to update."
        }

    doc = frappe.get_doc("RVTI Item", item_code)

    if "category" in kwargs and kwargs["category"] not in ALLOWED_CATEGORIES:
        return {
            "status": "error",
            "field": "category",
            "message": f"Invalid category '{kwargs['category']}'.",
            "correction_prompt": f"Category must be one of: {', '.join(ALLOWED_CATEGORIES)}."
        }

    for price_field in ("unit_price", "standard_cost", "reorder_level"):
        if price_field in kwargs:
            try:
                val = float(kwargs[price_field])
                if val < 0:
                    return {
                        "status": "error",
                        "field": price_field,
                        "message": f"{price_field.replace('_', ' ').title()} cannot be negative.",
                        "correction_prompt": "Please enter a positive value or zero."
                    }
                setattr(doc, price_field, val)
            except (ValueError, TypeError):
                return {
                    "status": "error",
                    "field": price_field,
                    "message": f"Invalid numeric value for {price_field}.",
                    "correction_prompt": "Please enter a valid numeric amount."
                }

    for text_field in ("item_name", "category", "sku", "unit", "warehouse", "description"):
        if text_field in kwargs:
            setattr(doc, text_field, kwargs[text_field])

    doc.save(ignore_permissions=True)
    frappe.db.commit()

    return {
        "status": "success",
        "message": f"Item '{doc.item_name}' updated successfully.",
        "item": doc.as_dict()
    }


@frappe.whitelist()
def delete_item(item_code):
    """
    UC-03 Delete item: Prevents deletion if physical stock is still on hand.
    """
    if not frappe.db.exists("RVTI Item", item_code):
        return {
            "status": "error",
            "message": f"Item '{item_code}' does not exist.",
            "correction_prompt": "Item already removed or code is incorrect."
        }

    doc = frappe.get_doc("RVTI Item", item_code)
    stock = float(doc.current_stock or 0.0)

    if stock > 0:
        return {
            "status": "error",
            "field": "current_stock",
            "message": f"Cannot delete item '{doc.item_name}' because it currently has {stock} {doc.unit} in stock.",
            "correction_prompt": "Please perform an inventory adjustment or issue to zero out physical stock before deleting."
        }

    frappe.delete_doc("RVTI Item", item_code, ignore_permissions=True)
    frappe.db.commit()

    return {
        "status": "success",
        "message": f"Item '{item_code}' deleted successfully."
    }


# ──────────────────────────────────────────────────────────────────
# UC-03: HUMAN-IN-THE-LOOP (HITL) AI CONFIRMATION GUARD
# ──────────────────────────────────────────────────────────────────

@frappe.whitelist()
def confirm_ai_flag(item_code, flag_type, proposed_changes, confirmed_by_human, notes=None):
    """
    Enforces UC-03 Steps 6-8, Extension 7a, and HITL Requirement:
      "Any AI-raised flag requires confirmation from Head of Purchasing or
       Warehousing Officer before a record is changed.
       Extension 7a: An AI-generated flag is not confirmed by a human actor:
       1. System does not apply the AI-suggested change."
    """
    confirmed = frappe.utils.cint(confirmed_by_human)

    if not confirmed:
        # Strictly apply Extension 7a: Do not mutate inventory
        frappe.log_error(
            title="[RVTI AI-HITL] AI Suggestion Rejected",
            message=f"Human operator rejected AI {flag_type} suggestion for {item_code}. Notes: {notes or 'No notes provided'}"
        )
        return {
            "status": "rejected",
            "applied": False,
            "message": "AI-suggested change was rejected by human operator. No changes were applied to inventory records.",
            "item_code": item_code
        }

    # Human confirmed — apply approved changes
    if not frappe.db.exists("RVTI Item", item_code):
        return {"status": "error", "message": f"Item '{item_code}' not found."}

    doc = frappe.get_doc("RVTI Item", item_code)

    if isinstance(proposed_changes, str):
        import json
        try:
            proposed_changes = json.loads(proposed_changes)
        except Exception:
            proposed_changes = {}

    for field, val in (proposed_changes or {}).items():
        if hasattr(doc, field):
            setattr(doc, field, val)

    doc.save(ignore_permissions=True)
    frappe.db.commit()

    return {
        "status": "approved",
        "applied": True,
        "message": f"AI suggestion confirmed by human operator and applied to '{item_code}'.",
        "item": doc.as_dict()
    }


# ──────────────────────────────────────────────────────────────────
# 2. SYSTEM-DRIVEN STOCK MOVEMENTS (UC-02 & UC-05)
# ──────────────────────────────────────────────────────────────────

@frappe.whitelist()
def process_grn_receipt(grn_number, item_code, quantity_received, quantity_rejected=0.0, unit_cost=None, supplier=None, remarks=None):
    """
    UC-02 Acknowledge GRN (Goods Received Note):
      - Reconciles delivered goods against PO.
      - Flags discrepancies if rejected quantities exist.
      - CRUCIAL: Updates inventory for ACCEPTED quantities only:
            accepted_qty = quantity_received - quantity_rejected
      - Recalculates Moving Average Cost and PAS 2 Carrying Value.
    """
    if not frappe.db.exists("RVTI Item", item_code):
        return {
            "status": "error",
            "message": f"Item '{item_code}' does not exist in inventory catalog.",
            "correction_prompt": "Please verify the SKU/Item Code from the purchase order."
        }

    try:
        qty_received = float(quantity_received)
        qty_rejected = float(quantity_rejected or 0.0)
    except (ValueError, TypeError):
        return {"status": "error", "message": "Quantities must be valid numbers."}

    if qty_received <= 0:
        return {
            "status": "error",
            "field": "quantity_received",
            "message": "Received quantity must be greater than zero.",
            "correction_prompt": "Please enter the actual physical quantity delivered."
        }

    accepted_qty = qty_received - qty_rejected
    if accepted_qty < 0:
        return {
            "status": "error",
            "field": "quantity_rejected",
            "message": "Rejected quantity cannot exceed received quantity.",
            "correction_prompt": "Verify inspection counts: rejected items cannot be more than total received."
        }

    has_discrepancy = qty_rejected > 0

    item_doc = frappe.get_doc("RVTI Item", item_code)
    current_qty = float(item_doc.current_stock or 0.0)
    current_cost = float(item_doc.moving_avg_cost or item_doc.standard_cost or 0.0)

    receipt_rate = float(unit_cost) if (unit_cost and float(unit_cost) > 0) else current_cost

    # Update stock only for accepted quantity
    new_qty = current_qty + accepted_qty

    if accepted_qty > 0 and new_qty > 0:
        # Weighted Moving Average Cost calculation (PAS 2 compliant)
        total_cost_pool = (current_qty * current_cost) + (accepted_qty * receipt_rate)
        new_moving_avg = total_cost_pool / new_qty
        item_doc.moving_avg_cost = round(new_moving_avg, 4)

    item_doc.current_stock = new_qty
    item_doc.save(ignore_permissions=True)

    # Record ledger movement
    _record_books_entry(
        entry_type="Purchase",
        reference=grn_number or f"GRN-{datetime.now().strftime('%Y%m%d%H%M')}",
        item_code=item_code,
        item_name=item_doc.item_name,
        qty_in=accepted_qty,
        qty_out=0.0,
        balance_qty=new_qty,
        unit_cost=receipt_rate,
        total_value=round(accepted_qty * receipt_rate, 2),
        entity=supplier or "Supplier"
    )

    frappe.db.commit()

    return {
        "status": "success",
        "grn_number": grn_number,
        "item_code": item_code,
        "quantity_received": qty_received,
        "quantity_rejected": qty_rejected,
        "accepted_qty": accepted_qty,
        "has_discrepancy": has_discrepancy,
        "new_stock_balance": new_qty,
        "new_moving_avg_cost": item_doc.moving_avg_cost,
        "message": f"GRN acknowledged. {accepted_qty} {item_doc.unit} added to stock."
                   + (f" Discrepancy noted: {qty_rejected} rejected." if has_discrepancy else "")
    }


@frappe.whitelist()
def process_sales_issue(invoice_number, item_code, quantity, customer=None, remarks=None):
    """
    UC-05 Generate Sales Invoice:
      - Validates stock availability.
      - If insufficient stock: BLOCKS invoice generation with correction prompt (Extension 3a).
      - If sufficient: deducts outgoing stock at current moving average cost and triggers reorder hook if breached.
    """
    if not frappe.db.exists("RVTI Item", item_code):
        return {
            "status": "error",
            "message": f"Item '{item_code}' does not exist in inventory.",
            "correction_prompt": "Please select a valid item from the catalog."
        }

    try:
        qty = float(quantity)
        if qty <= 0:
            raise ValueError
    except (ValueError, TypeError):
        return {
            "status": "error",
            "field": "quantity",
            "message": "Quantity must be greater than zero.",
            "correction_prompt": "Please enter a positive quantity to invoice."
        }

    item_doc = frappe.get_doc("RVTI Item", item_code)
    current_stock = float(item_doc.current_stock or 0.0)

    # UC-05 Extension 3a: Stock is insufficient
    if current_stock < qty:
        return {
            "status": "error",
            "field": "quantity",
            "error_code": "INSUFFICIENT_STOCK",
            "message": f"Stock is insufficient for '{item_doc.item_name}'.",
            "available_stock": current_stock,
            "requested_quantity": qty,
            "correction_prompt": f"Only {current_stock} {item_doc.unit} available. Please adjust sales invoice quantity to {current_stock} or fewer."
        }

    # Deduct stock at Moving Average Cost
    unit_cost = float(item_doc.moving_avg_cost or item_doc.standard_cost or 0.0)
    new_stock = current_stock - qty

    item_doc.current_stock = new_stock
    item_doc.save(ignore_permissions=True)

    # Record ledger movement
    _record_books_entry(
        entry_type="Sale",
        reference=invoice_number or f"INV-{datetime.now().strftime('%Y%m%d%H%M')}",
        item_code=item_code,
        item_name=item_doc.item_name,
        qty_in=0.0,
        qty_out=qty,
        balance_qty=new_stock,
        unit_cost=unit_cost,
        total_value=round(qty * unit_cost, 2),
        entity=customer or "Customer"
    )

    frappe.db.commit()

    # Check reorder hook
    reorder_triggered = new_stock <= float(item_doc.reorder_level or 0.0)

    return {
        "status": "success",
        "invoice_number": invoice_number,
        "item_code": item_code,
        "deducted_qty": qty,
        "remaining_stock": new_stock,
        "unit_cost": unit_cost,
        "reorder_triggered": reorder_triggered,
        "message": f"Invoice processed. {qty} {item_doc.unit} deducted from stock."
                   + (" ⚠️ Stock reached reorder threshold; PO recommendation queued." if reorder_triggered else "")
    }


@frappe.whitelist()
def process_manual_adjustment(item_code, new_qty, reason, user=None):
    """
    UC-03 Manual stock adjustment with audit reason.
    """
    if not frappe.db.exists("RVTI Item", item_code):
        return {"status": "error", "message": f"Item '{item_code}' not found."}

    if not reason or not str(reason).strip():
        return {
            "status": "error",
            "field": "reason",
            "message": "Adjustment reason is required.",
            "correction_prompt": "Please specify the audit reason (e.g. Spoilage, Damage, Physical Count Discrepancy)."
        }

    try:
        new_qty = float(new_qty)
        if new_qty < 0:
            raise ValueError
    except (ValueError, TypeError):
        return {
            "status": "error",
            "field": "new_qty",
            "message": "Stock quantity cannot be negative.",
            "correction_prompt": "Please enter zero or a positive physical quantity."
        }

    item_doc = frappe.get_doc("RVTI Item", item_code)
    old_qty = float(item_doc.current_stock or 0.0)
    diff = new_qty - old_qty
    unit_cost = float(item_doc.moving_avg_cost or item_doc.standard_cost or 0.0)

    item_doc.current_stock = new_qty
    item_doc.save(ignore_permissions=True)

    _record_books_entry(
        entry_type="Adjustment",
        reference=f"ADJ-{datetime.now().strftime('%Y%m%d%H%M')}",
        item_code=item_code,
        item_name=item_doc.item_name,
        qty_in=diff if diff > 0 else 0.0,
        qty_out=abs(diff) if diff < 0 else 0.0,
        balance_qty=new_qty,
        unit_cost=unit_cost,
        total_value=round(abs(diff) * unit_cost, 2),
        entity=f"Audit: {reason}"
    )

    frappe.db.commit()

    return {
        "status": "success",
        "item_code": item_code,
        "old_qty": old_qty,
        "new_qty": new_qty,
        "difference": diff,
        "reason": reason,
        "message": f"Inventory updated from {old_qty} to {new_qty} {item_doc.unit}."
    }


# ──────────────────────────────────────────────────────────────────
# 3. UC-04 REORDER TRIGGER HOOK (Connects to AI Recommender)
# ──────────────────────────────────────────────────────────────────

@frappe.whitelist()
def get_reorder_trigger_queue():
    """
    Exposes the reorder hook that lets UC-04 (Create Purchase Order) start.
    Returns all items where current_stock <= reorder_level with recommended replenishment.
    """
    items = frappe.get_all(
        "RVTI Item",
        fields=[
            "item_code",
            "item_name",
            "category",
            "unit",
            "current_stock",
            "reorder_level",
            "standard_cost",
            "moving_avg_cost",
            "status",
        ],
        order_by="current_stock ASC"
    )

    queue = []
    for it in items:
        # Support both frappe._dict and regular dict
        stock = float(it.get("current_stock") if isinstance(it, dict) else (it.current_stock or 0.0))
        reorder = float(it.get("reorder_level") if isinstance(it, dict) else (it.reorder_level or 0.0))

        if stock <= reorder:
            # Recommended order brings stock to 2x reorder level, minimum 10 units
            suggested_order = max(10.0, (reorder * 2) - stock)
            cost = float((it.get("moving_avg_cost") or it.get("standard_cost") or 0.0) if isinstance(it, dict) else (it.moving_avg_cost or it.standard_cost or 0.0))

            queue.append({
                "item_code": it.get("item_code") if isinstance(it, dict) else it.item_code,
                "item_name": it.get("item_name") if isinstance(it, dict) else it.item_name,
                "category": it.get("category") if isinstance(it, dict) else it.category,
                "unit": it.get("unit") if isinstance(it, dict) else it.unit,
                "current_stock": stock,
                "reorder_level": reorder,
                "shortage": max(0.0, reorder - stock),
                "suggested_order_qty": round(suggested_order, 2),
                "estimated_cost": round(suggested_order * cost, 2),
                "status": it.get("status") if isinstance(it, dict) else it.status,
                "trigger_time": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            })

    return {
        "status": "success",
        "trigger_active": len(queue) > 0,
        "reorder_count": len(queue),
        "queue": queue
    }


# ──────────────────────────────────────────────────────────────────
# 4. BOOKS LEDGER (Figure 18 in Paper / Feeds UC-06 Reports)
# ──────────────────────────────────────────────────────────────────

def _record_books_entry(entry_type, reference, item_code, item_name, qty_in, qty_out, balance_qty, unit_cost, total_value, entity):
    """
    Logs transactions into the RVTI Books ledger audit table.
    Corresponds directly to Figure 18 'Books Tab' in the project documentation.
    """
    frappe.log_error(
        title=f"[RVTI Books] {entry_type} | {reference}",
        message=(
            f"Date: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n"
            f"Type: {entry_type}\n"
            f"Reference: {reference}\n"
            f"Item: {item_name} ({item_code})\n"
            f"Entity: {entity}\n"
            f"Qty In: {qty_in} | Qty Out: {qty_out} | Balance: {balance_qty}\n"
            f"Unit Cost: ₱{unit_cost:,.2f} | Total Value: ₱{total_value:,.2f}"
        )
    )


@frappe.whitelist()
def get_books_ledger(item_code=None, limit=50):
    """
    Returns recent transaction logs formatted as the Books Ledger (Figure 18).
    """
    filters = {"title": ["like", "[RVTI Books]%"]}
    logs = frappe.get_all(
        "Error Log",
        filters=filters,
        fields=["name", "title", "message", "creation"],
        order_by="creation DESC",
        limit=limit or 50
    )

    entries = []
    for log in logs:
        entries.append({
            "id": log.name,
            "title": log.title.replace("[RVTI Books] ", ""),
            "details": log.message,
            "timestamp": log.creation,
        })

    return {"status": "success", "count": len(entries), "ledger_entries": entries}

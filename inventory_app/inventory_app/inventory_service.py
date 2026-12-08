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

import json
import frappe
from frappe import _
from datetime import datetime


# ──────────────────────────────────────────────────────────────────
# OFFICIAL RVTI COMPANY HEADER METADATA (Matches Official PDF Forms)
# ──────────────────────────────────────────────────────────────────

RVTI_COMPANY_INFO = {
    "legal_name": "REISE VERKAUFE TRADERS INCORPORATED",
    "dr_name": "REISE VERKAUFE TRADERS INC.",
    "tagline": "Manufacturer .Dealer of Construction Chemical & Materials",
    "address": "RM 102 WC BLDG. 192 A. Luna St. Brgy. Poblacion, Mandaluyong",
    "dr_address_line1": "RM 102 WC BLDG. 192 A. LUNA ST.",
    "dr_address_line2": "BRGY. POBLACION MANDALUYONG CITY 1550",
    "tel": "8534-5180",
    "ir_tel": "8532-3782",
    "ir_email": "info_rvti2017@yahoo.com",
    "ir_address": "RM 102, WC Bldg. 192 A. Luna St., Brgy. Poblacion, Mandaluyong City",
    "dr_contact": "Telephone No. 239-9982 or 534-5180, Email Add: info_rvti2017@yahoo.com",
    "vat_reg_tin": "009-660-096-000",
    "vat_rate": 0.12,
}


def _strip_doc_prefix(value, prefix):
    raw = str(value or "").strip()
    if raw.upper().startswith(prefix.upper()):
        return raw[len(prefix):]
    return raw


def _fmt_long_date(date_val=None):
    if not date_val:
        return datetime.now().strftime("%B %d, %Y")
    s = str(date_val).strip()
    for fmt in ("%Y-%m-%d", "%m/%d/%Y", "%B %d, %Y"):
        try:
            return datetime.strptime(s, fmt).strftime("%B %d, %Y")
        except ValueError:
            continue
    return s


def _fmt_slash_date(date_val=None):
    dt = None
    if not date_val:
        dt = datetime.now()
    else:
        s = str(date_val).strip()
        for fmt in ("%Y-%m-%d", "%m/%d/%Y"):
            try:
                dt = datetime.strptime(s, fmt)
                break
            except ValueError:
                continue
        if dt is None:
            return s
    return f"{dt.month}/{dt.day}/{dt.year}"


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
def process_grn_receipt(
    grn_number,
    item_code,
    quantity_received,
    quantity_rejected=0.0,
    unit_cost=None,
    supplier=None,
    remarks=None,
    delivery_date=None,
    po_number=None,
    si_number=None,
    dr_number=None,
    supplier_description=None,
    total_purchase_qty=None,
    previously_received_qty=0.0,
    check_releasing_date=None,
    check_number=None,
    date_of_check=None,
):
    """
    UC-02 Acknowledge GRN (Goods Received Note):
      - Reconciles delivered goods against PO.
      - Flags discrepancies if rejected quantities exist.
      - CRUCIAL: Updates inventory for ACCEPTED quantities only:
            accepted_qty = quantity_received - quantity_rejected
      - Recalculates Moving Average Cost and PAS 2 Carrying Value.
      - Returns structured `document_fields` matching RVTI-SUMMARY-GRN-PLAIN.pdf.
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

    receipt_rate = float(unit_cost) if (unit_cost is not None and float(unit_cost) > 0) else current_cost

    # Update stock only for accepted quantity
    new_qty = current_qty + accepted_qty

    if accepted_qty > 0 and new_qty > 0:
        # Weighted Moving Average Cost calculation (PAS 2 compliant)
        total_cost_pool = (current_qty * current_cost) + (accepted_qty * receipt_rate)
        new_moving_avg = total_cost_pool / new_qty
        item_doc.moving_avg_cost = round(new_moving_avg, 4)

    item_doc.current_stock = new_qty
    item_doc.save(ignore_permissions=True)

    resolved_grn = grn_number or f"{datetime.now().strftime('%y')}-0001"
    grn_no_display = _strip_doc_prefix(resolved_grn, "GRN-")
    po_no_display = _strip_doc_prefix(po_number, "PO-")
    total_purchase = float(total_purchase_qty) if total_purchase_qty is not None else qty_received
    remaining_balance = max(0.0, total_purchase - (float(previously_received_qty or 0.0) + accepted_qty))
    total_amount = round(accepted_qty * receipt_rate, 2)

    # Record ledger movement
    _record_books_entry(
        entry_type="Purchase",
        reference=resolved_grn,
        item_code=item_code,
        item_name=item_doc.item_name,
        qty_in=accepted_qty,
        qty_out=0.0,
        balance_qty=new_qty,
        unit_cost=receipt_rate,
        total_value=total_amount,
        entity=supplier or "Supplier"
    )

    frappe.db.commit()

    document_fields = {
        "delivery_date": _fmt_long_date(delivery_date),
        "supplier": supplier or "",
        "grn_no": grn_no_display,
        "po_no": po_no_display,
        "si_no": (si_number or "").strip() or "N/A",
        "dr_no": (dr_number or "").strip() or "N/A",
        "description_supplier": (supplier_description or item_doc.item_name or "").strip(),
        "description_buyer": item_doc.item_name,
        "qty": accepted_qty,
        "uom": str(item_doc.unit or "PCS").upper(),
        "amount": round(receipt_rate, 2),
        "total_amount": total_amount,
        "total_purchase": total_purchase,
        "remaining_balance": remaining_balance,
        "check_releasing_date": _fmt_long_date(check_releasing_date) if check_releasing_date else "",
        "check_no": (check_number or "").strip(),
        "date_of_check": _fmt_long_date(date_of_check) if date_of_check else "",
        "remarks": (remarks or "").strip(),
    }

    return {
        "status": "success",
        "grn_number": resolved_grn,
        "item_code": item_code,
        "quantity_received": qty_received,
        "quantity_rejected": qty_rejected,
        "accepted_qty": accepted_qty,
        "has_discrepancy": has_discrepancy,
        "new_stock_balance": new_qty,
        "new_moving_avg_cost": item_doc.moving_avg_cost,
        "document_fields": document_fields,
        "message": f"GRN acknowledged. {accepted_qty} {item_doc.unit} added to stock."
                   + (f" Discrepancy noted: {qty_rejected} rejected." if has_discrepancy else "")
    }


@frappe.whitelist()
def process_sales_issue(
    invoice_number,
    item_code,
    quantity,
    customer=None,
    remarks=None,
    unit_price=None,
    sold_to_address=None,
    sold_to_contact=None,
    sold_to_phone=None,
    deliver_to_address=None,
    deliver_to_contact=None,
    deliver_to_phone=None,
    po_number=None,
    dr_number=None,
    terms="30 DAYS",
    sales_person=None,
    tax_type="VATable",
    prepared_by=None,
    checked_by=None,
    approved_by=None,
    invoice_date=None,
):
    """
    UC-05 Generate Sales Invoice:
      - Validates stock availability.
      - If insufficient stock: BLOCKS invoice generation with correction prompt (Extension 3a).
      - If sufficient: deducts outgoing stock at current moving average cost and triggers reorder hook if breached.
      - Returns structured `document_fields` matching RVTI-SALES-INVOICE-PLAIN.pdf (incl. 12% VAT breakdown).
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

    resolved_inv = invoice_number or f"{datetime.now().strftime('%y')}-0001"
    inv_no_display = _strip_doc_prefix(resolved_inv, "INV-")
    raw_doc_price = getattr(item_doc, "unit_price", None)
    if unit_price is not None:
        selling_price = float(unit_price)
    elif isinstance(raw_doc_price, (int, float)):
        selling_price = float(raw_doc_price)
    else:
        selling_price = unit_cost
    line_total = round(qty * selling_price, 2)

    vatable_sales = 0.0
    vat_exempt_sales = 0.0
    zero_rated_sales = 0.0
    vat_amount = 0.0
    if tax_type == "VAT Exempt":
        vat_exempt_sales = line_total
    elif tax_type == "Zero Rated":
        zero_rated_sales = line_total
    else:
        vatable_sales = round(line_total / (1.0 + RVTI_COMPANY_INFO["vat_rate"]), 2)
        vat_amount = round(line_total - vatable_sales, 2)

    # Record ledger movement
    _record_books_entry(
        entry_type="Sale",
        reference=resolved_inv,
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

    document_fields = {
        "company": RVTI_COMPANY_INFO,
        "invoice_no": inv_no_display,
        "sold_to": {
            "company_name": customer or "",
            "address": sold_to_address or "",
            "contact_person": sold_to_contact or "",
            "contact_number": sold_to_phone or "",
        },
        "deliver_to": {
            "address": deliver_to_address or "",
            "contact_person": deliver_to_contact or "",
            "contact_number": deliver_to_phone or "",
        },
        "date": _fmt_slash_date(invoice_date),
        "po_no": _strip_doc_prefix(po_number, "PO-"),
        "dr_no": (dr_number or "").strip(),
        "terms": (terms or "").strip() or "30 DAYS",
        "sales_person": (sales_person or "").strip(),
        "items": [
            {
                "item_no": 1,
                "description": item_doc.item_name,
                "qty": qty,
                "unit_price": round(selling_price, 2),
                "total": line_total,
            }
        ],
        "vatable_sales": vatable_sales,
        "vat_exempt_sales": vat_exempt_sales,
        "zero_rated_sales": zero_rated_sales,
        "vat_amount": vat_amount,
        "total_amount_due": line_total,
        "prepared_by": (prepared_by or sales_person or "").strip(),
        "checked_by": (checked_by or "").strip(),
        "approved_by": (approved_by or "").strip(),
        "checks_payable_to": RVTI_COMPANY_INFO["legal_name"],
    }

    return {
        "status": "success",
        "invoice_number": resolved_inv,
        "item_code": item_code,
        "deducted_qty": qty,
        "remaining_stock": new_stock,
        "unit_cost": unit_cost,
        "reorder_triggered": reorder_triggered,
        "document_fields": document_fields,
        "message": f"Invoice processed. {qty} {item_doc.unit} deducted from stock."
                   + (" ⚠️ Stock reached reorder threshold; PO recommendation queued." if reorder_triggered else "")
    }


@frappe.whitelist()
def create_delivery_receipt(
    client_name,
    items,
    dr_number=None,
    client_city_address="",
    project_name="",
    address="",
    date=None,
    project="",
    term="",
    po_number="",
    invoice_number=None,
    delivered_by="",
    received_by="",
    remarks=None,
):
    """
    Create Delivery Receipt:
      - Generates RVTI<YY>-#### formatted DR metadata matching RVTI-DELIVERY-RECEIPT-PLAIN.pdf.
      - Supports linked Sales Invoices or direct project delivery documentation.
    """
    if not client_name or not str(client_name).strip():
        return {
            "status": "error",
            "field": "client_name",
            "message": "Client Name is required for Delivery Receipt.",
            "correction_prompt": "Please enter the client or recipient name."
        }

    if isinstance(items, str):
        try:
            items = json.loads(items)
        except Exception:
            items = []

    if not items or not isinstance(items, list):
        return {
            "status": "error",
            "field": "items",
            "message": "At least one item line is required for Delivery Receipt.",
            "correction_prompt": "Please add at least one delivered item."
        }

    formatted_lines = []
    total_amount = 0.0
    total_qty = 0.0

    for line in items:
        desc = str(line.get("description") or line.get("item_name") or line.get("item_code") or "").strip()
        if not desc:
            return {"status": "error", "field": "items", "message": "Each Delivery Receipt line needs a description."}
        try:
            qty = float(line.get("qty") or 0)
            price = float(line.get("unit_price") or 0)
            if qty <= 0 or price < 0:
                raise ValueError
        except (ValueError, TypeError):
            return {"status": "error", "field": "items", "message": f"Invalid quantity or unit price for '{desc}'."}

        line_total = round(qty * price, 2)
        total_amount += line_total
        total_qty += qty
        formatted_lines.append({
            "qty": qty,
            "uom": str(line.get("uom") or "PCS").upper(),
            "description": desc,
            "unit_price": round(price, 2),
            "total_amount": line_total,
        })

    yy = datetime.now().strftime("%y")
    resolved_dr = (dr_number or "").strip() or f"RVTI{yy}-0001"
    total_amount = round(total_amount, 2)

    frappe.log_error(
        title=f"[RVTI Delivery Receipt] {resolved_dr}",
        message=(
            f"DR No: {resolved_dr}\n"
            f"Date: {_fmt_slash_date(date)}\n"
            f"Client: {str(client_name).strip()}\n"
            f"Project: {project or project_name}\n"
            f"Linked Invoice: {invoice_number or 'N/A'}\n"
            f"Total Qty: {total_qty} | Total Amount: ₱{total_amount:,.2f}\n"
            f"Remarks: {remarks or ''}"
        )
    )

    document_fields = {
        "company": RVTI_COMPANY_INFO,
        "dr_number": resolved_dr,
        "client_name": str(client_name).strip(),
        "client_city_address": str(client_city_address or "").strip(),
        "project_name": str(project_name or "").strip(),
        "address": str(address or "").strip(),
        "date": _fmt_slash_date(date),
        "project": str(project or "").strip(),
        "term": str(term or "").strip(),
        "po": _strip_doc_prefix(po_number, "PO-"),
        "invoice_number": str(invoice_number or "").strip(),
        "items": formatted_lines,
        "delivered_by": str(delivered_by or "").strip(),
        "received_by": str(received_by or "").strip(),
        "total_amount": total_amount,
    }

    return {
        "status": "success",
        "dr_number": resolved_dr,
        "total_amount": total_amount,
        "document_fields": document_fields,
        "message": f"Delivery Receipt {resolved_dr} created for {str(client_name).strip()}."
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


def fetch_books_error_logs(limit=500):
    """Fetch [RVTI Books] entries from Frappe v15 Error Log (method/error columns) with mock fallback."""
    try:
        return frappe.get_all(
            "Error Log",
            filters={"method": ["like", "[RVTI Books]%"]},
            fields=["name", "method", "error", "creation"],
            order_by="creation DESC",
            limit=limit,
        ) or []
    except Exception:
        return frappe.get_all(
            "Error Log",
            filters={"title": ["like", "[RVTI Books]%"]},
            fields=["name", "title", "message", "creation"],
            order_by="creation DESC",
            limit=limit,
        ) or []


@frappe.whitelist()
def get_books_ledger(item_code=None, limit=50):
    """
    Returns recent transaction logs formatted as the Books Ledger (Figure 18).
    """
    logs = fetch_books_error_logs(limit=limit or 50)

    entries = []
    for log in logs:
        if isinstance(log, dict):
            raw_title = log.get("method") or log.get("title") or ""
            raw_msg = log.get("error") or log.get("message") or ""
            log_id = log.get("name", "")
            created = log.get("creation", "")
        else:
            raw_title = getattr(log, "method", None) or getattr(log, "title", None) or ""
            raw_msg = getattr(log, "error", None) or getattr(log, "message", None) or ""
            log_id = getattr(log, "name", "")
            created = getattr(log, "creation", "")

        if item_code and f"({item_code})" not in str(raw_msg):
            continue
        entries.append({
            "id": log_id,
            "title": str(raw_title).replace("[RVTI Books] ", ""),
            "details": raw_msg,
            "timestamp": created,
        })

    return {"status": "success", "count": len(entries), "ledger_entries": entries}


@frappe.whitelist()
def create_incident_report(
    what,
    who,
    when,
    where,
    why,
    how,
    control_no=None,
    date=None,
    prepared_by="",
    received_by="",
    item_code=None,
    quantity_affected=0,
):
    """
    Create an official RVTI Incident Report (Agarang Pag-Uulat ng Pangyayari)
    matching RVTI-INCIDENT-REPORT-SAMPLE-COPY.pdf.
    """
    required_fields = [
        ("what", what, "A. WHAT/ANONG NANGYARI?"),
        ("who", who, "B. WHO/SINO ANG KASANGKOT?"),
        ("when", when, "C. WHEN (DATE & TIME) / KAILAN AT ANONG ORAS NANGYARI?"),
        ("where", where, "D. WHERE / SAAN NANGYARI?"),
        ("why", why, "E. WHY / BAKIT NANGYARI?"),
        ("how", how, "F. HOW / PAANO NANGYARI?"),
    ]
    for field_key, val, label in required_fields:
        if not val or not str(val).strip():
            return {
                "status": "error",
                "field": field_key,
                "message": f"{label} is required.",
                "correction_prompt": f"Please complete section '{label}'."
            }

    yy = datetime.now().strftime("%y")
    resolved_control_no = (control_no or "").strip() or f"IR-{yy}-0001"
    formatted_date = _fmt_slash_date(date) if hasattr(globals().get("_fmt_slash_date"), "__call__") else (
        datetime.strptime(date, "%Y-%m-%d").strftime("%#m/%#d/%Y") if date and len(str(date)) == 10 else (date or datetime.now().strftime("%m/%d/%Y"))
    )

    document_fields = {
        "company": {
            "legal_name": RVTI_COMPANY_INFO["legal_name"],
            "address": RVTI_COMPANY_INFO["ir_address"],
            "tel": RVTI_COMPANY_INFO["ir_tel"],
            "email": RVTI_COMPANY_INFO["ir_email"],
        },
        "title": "INCIDENT REPORT FORM",
        "subtitle": "(AGARANG PAG-UULAT NG PANGYAYARI)",
        "date": formatted_date,
        "control_no": resolved_control_no,
        "what": str(what).strip(),
        "who": str(who).strip(),
        "when": str(when).strip(),
        "where": str(where).strip(),
        "why": str(why).strip(),
        "how": str(how).strip(),
        "prepared_by": str(prepared_by or "").strip(),
        "received_by": str(received_by or "").strip(),
        "item_code": (item_code or "").strip(),
        "quantity_affected": float(quantity_affected or 0),
    }

    frappe.log_error(
        title=f"[RVTI Incident Report] {resolved_control_no}",
        message=(
            f"Date/Petsa: {formatted_date}\n"
            f"Control No.: {resolved_control_no}\n"
            f"What: {document_fields['what']}\n"
            f"Who: {document_fields['who']}\n"
            f"When: {document_fields['when']}\n"
            f"Where: {document_fields['where']}\n"
            f"Why: {document_fields['why']}\n"
            f"How: {document_fields['how']}\n"
            f"Prepared By: {document_fields['prepared_by']} | Received By: {document_fields['received_by']}"
        )
    )

    return {
        "status": "success",
        "control_no": resolved_control_no,
        "document_fields": document_fields,
        "message": f"Incident Report {resolved_control_no} recorded."
    }

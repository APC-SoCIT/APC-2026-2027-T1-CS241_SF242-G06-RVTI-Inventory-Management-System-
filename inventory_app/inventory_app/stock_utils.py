# Copyright (c) 2026, Reise Verkaufe Traders, Incorporated (RVTI)
# stock_utils.py — Real-Time Multi-Warehouse Stock Balance Ledger
#
# Provides whitelisted API functions for querying per-warehouse
# stock balances by scanning all Submitted RVTI Stock Entry Items.
#
# How it works:
#   Every submitted Stock Entry Item row has from_warehouse, to_warehouse,
#   and qty. We aggregate:
#     • qty added to to_warehouse   → positive
#     • qty removed from from_warehouse → negative
#   Plus the seed data opening balances from the RVTI Item master.
#
# Usage from Frappe Desk, API calls, or other Python modules:
#   from inventory_app.stock_utils import get_stock_balance
#   balance = get_stock_balance("AGG-001")                    # all warehouses
#   balance = get_stock_balance("AGG-001", "Main Warehouse")  # single warehouse

import frappe
from frappe import _


@frappe.whitelist()
def get_stock_balance(item_code, warehouse=None):
    """
    Returns the real-time stock balance for an item, broken down by warehouse.

    Args:
        item_code (str): The RVTI Item code (e.g. "AGG-001").
        warehouse (str, optional): If specified, returns balance for that
                                   warehouse only. Otherwise returns all.

    Returns:
        dict: {
            "item_code": "AGG-001",
            "item_name": "Gravel 3/4\"",
            "total_qty": 200.0,
            "warehouses": {
                "Main Warehouse": 50.0,
                "Yard A": 150.0,
                "Transit": 0.0,
                ...
            }
        }
    """
    # Validate item exists
    if not frappe.db.exists("RVTI Item", item_code):
        frappe.throw(_("Item {0} does not exist.").format(item_code))

    item_doc = frappe.get_cached_doc("RVTI Item", item_code)

    # Build per-warehouse balances from submitted stock entry items
    warehouse_balances = _compute_warehouse_balances(item_code)

    if warehouse:
        # Return single warehouse
        qty = warehouse_balances.get(warehouse, 0.0)
        return {
            "item_code": item_code,
            "item_name": item_doc.item_name,
            "total_qty": qty,
            "warehouses": {warehouse: qty},
        }

    # Return all warehouses
    total = sum(warehouse_balances.values())
    return {
        "item_code": item_code,
        "item_name": item_doc.item_name,
        "total_qty": total,
        "warehouses": warehouse_balances,
    }


@frappe.whitelist()
def get_stock_balance_all_items(warehouse=None):
    """
    Returns stock balances for ALL RVTI Items, optionally filtered
    to a single warehouse.

    Returns:
        list[dict]: Each entry contains item_code, item_name,
                    total_qty, and warehouses breakdown.
    """
    items = frappe.get_all(
        "RVTI Item",
        fields=["item_code", "item_name"],
        order_by="item_code",
    )

    results = []
    for item in items:
        balance = get_stock_balance(item.item_code, warehouse)
        results.append(balance)

    return results


@frappe.whitelist()
def get_warehouse_summary(warehouse_name):
    """
    Returns all items and their quantities in a specific warehouse.

    Args:
        warehouse_name (str): Name of the RVTI Warehouse.

    Returns:
        dict: {
            "warehouse": "Main Warehouse",
            "warehouse_type": "Main Warehouse",
            "is_transit": 0,
            "items": [
                {"item_code": "AGG-001", "item_name": "Gravel 3/4\"", "qty": 50.0},
                ...
            ],
            "total_items": 5,
            "total_qty": 320.0
        }
    """
    if not frappe.db.exists("RVTI Warehouse", warehouse_name):
        frappe.throw(_("Warehouse {0} does not exist.").format(warehouse_name))

    wh_doc = frappe.get_cached_doc("RVTI Warehouse", warehouse_name)

    # Get all items and compute their balance in this warehouse
    all_items = frappe.get_all(
        "RVTI Item",
        fields=["item_code", "item_name"],
        order_by="item_code",
    )

    items_in_warehouse = []
    total_qty = 0.0

    for item in all_items:
        balances = _compute_warehouse_balances(item.item_code)
        qty = balances.get(warehouse_name, 0.0)
        if qty > 0:
            items_in_warehouse.append({
                "item_code": item.item_code,
                "item_name": item.item_name,
                "qty": qty,
            })
            total_qty += qty

    return {
        "warehouse": warehouse_name,
        "warehouse_type": wh_doc.warehouse_type,
        "is_transit": wh_doc.is_transit,
        "items": items_in_warehouse,
        "total_items": len(items_in_warehouse),
        "total_qty": total_qty,
    }


def get_warehouse_qty(item_code, warehouse_name):
    """
    Internal helper — returns the numeric qty of a single item
    in a single warehouse. Used by stock_entry validation for
    per-warehouse sufficiency checks.

    Args:
        item_code (str): The RVTI Item code.
        warehouse_name (str): The warehouse to check.

    Returns:
        float: Available quantity in that warehouse.
    """
    balances = _compute_warehouse_balances(item_code)
    return balances.get(warehouse_name, 0.0)


# ──────────────────────────────────────────────────────────────────
# INTERNAL: Compute per-warehouse balances from the stock ledger
# ──────────────────────────────────────────────────────────────────

def _compute_warehouse_balances(item_code):
    """
    Scans all Submitted RVTI Stock Entry Item rows for the given item
    and computes per-warehouse balances.

    Logic:
      • Rows with to_warehouse   → add qty to that warehouse
      • Rows with from_warehouse → subtract qty from that warehouse

    Also accounts for the item's seed/opening stock by assigning it
    to the item's primary warehouse if no stock entries exist yet.

    Returns:
        dict: { "warehouse_name": qty, ... }
    """
    balances = {}

    # Initialize all known warehouses to 0
    warehouses = frappe.get_all("RVTI Warehouse", pluck="name")
    for wh in warehouses:
        balances[wh] = 0.0

    # Query all submitted stock entry item rows for this item
    # Join with parent to filter by docstatus = 1 (Submitted)
    entries = frappe.db.sql(
        """
        SELECT
            sei.from_warehouse,
            sei.to_warehouse,
            sei.qty
        FROM `tabRVTI Stock Entry Item` sei
        INNER JOIN `tabRVTI Stock Entry` se
            ON se.name = sei.parent
        WHERE sei.item = %(item_code)s
          AND se.docstatus = 1
        ORDER BY se.posting_date, se.creation
        """,
        {"item_code": item_code},
        as_dict=True,
    )

    # Apply each movement
    for entry in entries:
        qty = entry.qty or 0.0

        if entry.to_warehouse:
            wh = entry.to_warehouse
            if wh not in balances:
                balances[wh] = 0.0
            balances[wh] += qty

        if entry.from_warehouse:
            wh = entry.from_warehouse
            if wh not in balances:
                balances[wh] = 0.0
            balances[wh] -= qty

    # If no stock entries exist at all, fall back to the item's
    # seed data: assign current_stock to the primary warehouse
    if not entries:
        item_doc = frappe.get_cached_doc("RVTI Item", item_code)
        seed_stock = item_doc.current_stock or 0.0
        primary_wh = item_doc.warehouse

        if seed_stock > 0 and primary_wh:
            if primary_wh not in balances:
                balances[primary_wh] = 0.0
            balances[primary_wh] = seed_stock

    # Remove warehouses with zero balance for cleaner output
    balances = {wh: qty for wh, qty in balances.items() if qty != 0.0}

    return balances


# ──────────────────────────────────────────────────────────────────
# INVENTORY VALUATION & MOVING AVERAGE COSTING ("The Books")
# ──────────────────────────────────────────────────────────────────

@frappe.whitelist()
def get_inventory_valuation(item_code=None, category=None):
    """
    Returns inventory valuation reports calculated via Weighted Moving Average Cost.
    Directly satisfies accounting audit and stock ledger requirements for the books.

    Args:
        item_code (str, optional): Specific item code filter.
        category (str, optional): Category filter (Aggregates, Fluids, Synthetics, Tools).

    Returns:
        dict: {
            "total_items": 13,
            "total_stock_units": 3940.0,
            "total_valuation": 850450.00,
            "items": [...],
            "by_category": {
                "Aggregates": {"qty": ..., "value": ...},
                ...
            }
        }
    """
    filters = {}
    if item_code:
        filters["item_code"] = item_code
    if category:
        filters["category"] = category

    items = frappe.get_all(
        "RVTI Item",
        filters=filters,
        fields=[
            "item_code",
            "item_name",
            "category",
            "unit",
            "current_stock",
            "standard_cost",
            "moving_avg_cost",
            "unit_price",
            "total_inventory_value",
            "status",
        ],
        order_by="category, item_code",
    )

    total_units = 0.0
    total_val = 0.0
    by_category = {}

    formatted_items = []
    for item in items:
        stock = float(item.current_stock or 0.0)
        avg_cost = float(item.moving_avg_cost or item.standard_cost or 0.0)
        line_val = round(stock * avg_cost, 2)

        total_units += stock
        total_val += line_val

        cat = item.category or "Other"
        if cat not in by_category:
            by_category[cat] = {"count": 0, "total_qty": 0.0, "total_value": 0.0}
        by_category[cat]["count"] += 1
        by_category[cat]["total_qty"] += stock
        by_category[cat]["total_value"] = round(by_category[cat]["total_value"] + line_val, 2)

        formatted_items.append({
            "item_code": item.item_code,
            "item_name": item.item_name,
            "category": item.category,
            "unit": item.unit,
            "current_stock": stock,
            "unit_cost": avg_cost,
            "standard_cost": float(item.standard_cost or 0.0),
            "selling_price": float(item.unit_price or 0.0),
            "inventory_value": line_val,
            "status": item.status,
        })

    return {
        "total_items": len(formatted_items),
        "total_stock_units": round(total_units, 2),
        "total_valuation": round(total_val, 2),
        "by_category": by_category,
        "items": formatted_items,
    }


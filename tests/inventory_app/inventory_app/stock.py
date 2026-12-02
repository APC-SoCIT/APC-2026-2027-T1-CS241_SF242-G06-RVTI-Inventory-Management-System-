"""Stock helpers shared by the GRN (adds stock) and the Sales Invoice (deducts stock).

Stock lives on RVTI Item.current_stock. Every change also writes an RVTI Stock Entry,
so the stock log shows where each movement came from (the GRN or invoice number).
"""
import frappe
from frappe.utils import flt, nowdate

from inventory_app.rules import item_status


def get_item_name_and_unit(item, row_no=None):
    """(item_name, unit) of an item, or a clear error if the item does not exist."""
    values = frappe.db.get_value("RVTI Item", item, ["item_name", "unit"])
    if not values:
        where = f"Row {row_no}: " if row_no else ""
        frappe.throw(f"{where}item {item} does not exist.")
    return values


def get_available(item):
    """Current stock of one item (0 if the item does not exist)."""
    return flt(frappe.db.get_value("RVTI Item", item, "current_stock"))


def get_available_many(items):
    return {item: get_available(item) for item in set(items)}


def apply_stock_change(item, delta):
    """Adds `delta` (negative to deduct) to the item's stock and refreshes its status.

    The item row is locked first, so two users issuing invoices at the same moment cannot
    both spend the same stock. Never lets stock go below zero. Permissions are bypassed on
    purpose: Sales may only read items, but issuing an invoice still has to deduct stock.
    """
    row = frappe.db.get_value(
        "RVTI Item", item, ["current_stock", "reorder_level", "status"], as_dict=True, for_update=True
    )
    if not row:
        frappe.throw(f"Item {item} does not exist.")
    new_stock = flt(row.current_stock) + flt(delta)
    if new_stock < 0:
        frappe.throw(f"Not enough stock for {item}: available {flt(row.current_stock):g}, needed {-flt(delta):g}.")
    frappe.db.set_value(
        "RVTI Item",
        item,
        {"current_stock": new_stock, "status": item_status(new_stock, row.reorder_level, row.status)},
    )
    return new_stock


def log_stock_entry(entry_type, rows, reference, inbound=None, supplier=None, customer=None, remarks=None):
    """Writes a stock log (RVTI Stock Entry) for a movement.

    rows: list of dicts with item, qty and warehouse (to_warehouse for stock coming in,
    from_warehouse for stock going out) plus unit_price. `inbound` says which warehouse
    column to fill; it defaults to True for a Receipt and False for anything else.
    """
    if inbound is None:
        inbound = entry_type == "Receipt"
    items, total_qty, total_value = [], 0.0, 0.0
    for r in rows:
        qty, price = flt(r.get("qty")), flt(r.get("unit_price"))
        value = qty * price
        line = {"item": r["item"], "qty": qty, "unit_price": price, "total_value": value}
        warehouse = r.get("warehouse")
        if warehouse:
            line["to_warehouse" if inbound else "from_warehouse"] = warehouse
        items.append(line)
        total_qty += qty
        total_value += value
    entry = {
        "doctype": "RVTI Stock Entry",
        "naming_series": "RVTI-SE-.YYYY.-.####",
        "entry_type": entry_type,
        "posting_date": nowdate(),
        "reference_doc": reference,
        "items": items,
        "total_qty": total_qty,
        "total_value": total_value,
        "status": "Submitted",
        "remarks": remarks,
    }
    if supplier:
        entry["supplier"] = supplier
    if customer:
        entry["customer"] = customer
    doc = frappe.get_doc(entry)
    doc.insert(ignore_permissions=True)
    return doc.name

import frappe

from inventory_app.commercial import flt, stock_status


def get_stock(item):
    return flt(frappe.db.get_value("RVTI Item", item, "current_stock"))


def adjust_stock(item, delta):
    """Add (positive) or remove (negative) stock on an RVTI Item."""
    current = get_stock(item)
    new_stock = current + flt(delta)
    if new_stock < 0:
        frappe.throw(f"Not enough stock for {item}. Available: {current}.")

    reorder = frappe.db.get_value("RVTI Item", item, "reorder_level")
    frappe.db.set_value(
        "RVTI Item",
        item,
        {"current_stock": new_stock, "status": stock_status(new_stock, reorder)},
    )
    return new_stock


def create_stock_entry(entry_type, rows, supplier=None, customer=None, reference_doc=None, remarks=None):
    """Write a submitted RVTI Stock Entry so every stock change has a log.

    rows: list of dicts with item, qty and optional to_warehouse / from_warehouse.
    """
    entry = frappe.new_doc("RVTI Stock Entry")
    entry.naming_series = "RVTI-SE-.YYYY.-.####"
    entry.entry_type = entry_type
    entry.posting_date = frappe.utils.today()
    entry.supplier = supplier
    entry.customer = customer
    entry.reference_doc = reference_doc
    entry.status = "Submitted"
    entry.remarks = remarks

    total_qty = 0.0
    total_value = 0.0
    for r in rows:
        price = flt(frappe.db.get_value("RVTI Item", r["item"], "unit_price"))
        value = flt(r["qty"]) * price
        total_qty += flt(r["qty"])
        total_value += value
        entry.append(
            "items",
            {
                "item": r["item"],
                "qty": r["qty"],
                "to_warehouse": r.get("to_warehouse"),
                "from_warehouse": r.get("from_warehouse"),
                "total_value": value,
            },
        )

    entry.total_qty = total_qty
    entry.total_value = total_value
    entry.insert(ignore_permissions=True)
    return entry.name

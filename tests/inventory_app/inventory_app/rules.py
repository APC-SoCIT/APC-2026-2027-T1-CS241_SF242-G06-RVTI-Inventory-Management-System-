"""Pure business rules for the commercial workflows (no Frappe imports, so they are easy to test).

Used by the RVTI GRN, Purchase Order and Sales Invoice controllers.
"""

GOOD = "Good"
SHORTAGE = "Shortage"
OVER_DELIVERY = "Over-delivery"
DAMAGED = "Damaged"


def _num(value):
    try:
        return float(value or 0)
    except (TypeError, ValueError):
        return 0.0


def compare_delivery_line(ordered, previously_received, received, rejected=0, condition=GOOD):
    """Compares one delivered line against its purchase order line (UC-02).

    ordered              quantity on the PO
    previously_received  quantity already accepted from earlier GRNs of the same PO
    received             quantity that physically arrived on this delivery
    rejected             part of `received` that is refused (damaged, wrong item, ...)
    condition            "Good" or "Damaged"

    Returns a dict with outstanding, accepted, flags (list) and a short summary text.
    The flags are what the Head of Purchasing sees before signing off:
      Shortage       less arrived than is still outstanding on the PO
      Over-delivery  more arrived than is still outstanding on the PO
      Damaged        some goods are rejected, or the condition is not Good
    """
    ordered, previously_received = _num(ordered), _num(previously_received)
    received, rejected = _num(received), _num(rejected)
    outstanding = max(ordered - previously_received, 0.0)
    accepted = received - rejected

    flags, parts = [], []
    if received < outstanding:
        flags.append(SHORTAGE)
        parts.append(f"Shortage of {_fmt(outstanding - received)}")
    elif received > outstanding:
        flags.append(OVER_DELIVERY)
        parts.append(f"Over-delivery of {_fmt(received - outstanding)}")
    if rejected > 0 or (condition or GOOD) != GOOD:
        flags.append(DAMAGED)
        parts.append(f"{_fmt(rejected)} rejected" if rejected > 0 else "Damaged condition")

    return {
        "outstanding": outstanding,
        "accepted": accepted,
        "flags": flags,
        "summary": ", ".join(parts),
    }


def validate_delivery_line(received, rejected):
    """Returns an error message for impossible quantities, or None if they are fine."""
    received, rejected = _num(received), _num(rejected)
    if received < 0 or rejected < 0:
        return "Quantities cannot be negative."
    if rejected > received:
        return "Rejected quantity cannot be more than the received quantity."
    return None


def po_is_fully_received(lines):
    """lines: iterable of (ordered_qty, received_qty). True when every line is covered."""
    lines = list(lines)
    return bool(lines) and all(_num(received) >= _num(ordered) for ordered, received in lines)


def stock_shortfalls(requested, available):
    """requested: {item: qty}, available: {item: qty}.
    Returns [(item, requested, available)] for every item that cannot be covered (UC-05)."""
    short = []
    for item, qty in requested.items():
        have = _num(available.get(item))
        if _num(qty) > have:
            short.append((item, _num(qty), have))
    return short


def aggregate_quantities(rows):
    """rows: iterable of (item, qty). Sums the quantity per item, so the same item on two
    lines is checked against stock once."""
    totals = {}
    for item, qty in rows:
        totals[item] = totals.get(item, 0.0) + _num(qty)
    return totals


def item_status(current_stock, reorder_level, previous_status=None):
    """Status shown on RVTI Item after its stock changes."""
    if previous_status == "In Transit":
        return previous_status
    current_stock, reorder_level = _num(current_stock), _num(reorder_level)
    if current_stock <= 0:
        return "Out of Stock"
    if current_stock <= reorder_level:
        return "Low Stock"
    return "In Stock"


def _fmt(value):
    value = _num(value)
    return str(int(value)) if value == int(value) else f"{value:g}"

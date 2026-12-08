"""Plain Python rules for purchasing, GRN and sales invoices.

No frappe import here, so the rules can be tested without a bench.
"""

ROLE_PURCHASING = "Head of Purchasing"
ROLE_WAREHOUSING = "Warehousing Officer"
ROLE_SALES = "Head of Sales"
ROLE_ACCOUNTING = "Head of Accounting"
ROLE_ADMIN = ROLE_PURCHASING

# ── Purchase Order workflow ──────────────────────────────────────
# Draft -> Pending Approval -> Issued -> Completed
# Pending Approval can also be Rejected (UC-04 alt flow 5b)
PO_TRANSITIONS = {
    "Draft": ["Pending Approval"],
    "Pending Approval": ["Issued", "Rejected", "Draft"],
    "Issued": ["Completed"],
    "Completed": [],
    "Rejected": [],
}

# Completed is set by the GRN sign-off, which only Purchasing does.
PO_STATUS_ROLES = {
    "Pending Approval": [ROLE_PURCHASING, ROLE_ADMIN],
    "Issued": [ROLE_PURCHASING, ROLE_ADMIN],
    "Rejected": [ROLE_PURCHASING, ROLE_ADMIN],
    "Draft": [ROLE_PURCHASING, ROLE_ADMIN],
    "Completed": [ROLE_PURCHASING, ROLE_ADMIN],
}

# ── GRN workflow ─────────────────────────────────────────────────
# Draft -> Pending Sign-off -> Acknowledged
GRN_TRANSITIONS = {
    "Draft": ["Pending Sign-off"],
    "Pending Sign-off": ["Acknowledged"],
    "Acknowledged": [],
}

# The Head of Purchasing handles the GRN, not Warehousing.
GRN_STATUS_ROLES = {
    "Pending Sign-off": [ROLE_PURCHASING, ROLE_ADMIN],
    "Acknowledged": [ROLE_PURCHASING, ROLE_ADMIN],
}

# How the Head of Purchasing settles a mismatch before sign-off
GRN_RESOLUTIONS = [
    "Confirm Accepted Quantities",
    "Return to Supplier",
    "Quarantine Holding",
]

# ── Sales invoice workflow ───────────────────────────────────────
SI_TRANSITIONS = {
    "Draft": ["Issued"],
    "Issued": [],
}

# Sales, Accounting, and Head of Purchasing (full access) can issue invoices
SI_STATUS_ROLES = {
    "Issued": [ROLE_SALES, ROLE_ACCOUNTING, ROLE_PURCHASING],
}


def can_transition(transitions, old_status, new_status):
    if old_status == new_status:
        return True
    return new_status in transitions.get(old_status, [])


def roles_allow(status_roles, new_status, user_roles):
    allowed = status_roles.get(new_status)
    if not allowed:
        return True
    return any(r in allowed for r in user_roles)


def flt(value):
    try:
        return float(value or 0)
    except (TypeError, ValueError):
        return 0.0


def line_amount(qty, rate):
    return round(flt(qty) * flt(rate), 2)


def total_amount(lines):
    return round(sum(line_amount(l.get("qty"), l.get("rate")) for l in lines), 2)


# ── GRN vs PO comparison ─────────────────────────────────────────
def compare_grn_line(ordered_qty, previously_received, received_qty, rejected_qty, condition="Good"):
    """Compare one delivered line against the PO.

    outstanding = ordered - already received on earlier GRNs
    accepted    = good units, capped at outstanding
    returned    = everything not accepted (rejected + extra units)
    """
    ordered = flt(ordered_qty)
    before = flt(previously_received)
    received = flt(received_qty)
    rejected = flt(rejected_qty)

    outstanding = max(ordered - before, 0.0)
    good = max(received - rejected, 0.0)
    accepted = min(good, outstanding)
    returned = max(received - accepted, 0.0)

    issues = []
    if rejected > 0:
        issues.append("Damaged" if condition == "Damaged" else "Rejected")
    if received < outstanding:
        issues.append("Shortage")
    elif received > outstanding:
        issues.append("Over-delivery")

    return {
        "outstanding_qty": outstanding,
        "accepted_qty": accepted,
        "returned_qty": returned,
        "discrepancy": ", ".join(issues),
    }


def summarize_grn(lines):
    """Return (has_discrepancy, summary text) for a list of GRN lines."""
    parts = []
    for line in lines:
        if line.get("discrepancy"):
            name = line.get("item_name") or line.get("item") or "Item"
            parts.append(f"{name}: {line['discrepancy']}")
    return (len(parts) > 0, "; ".join(parts))


def po_fully_received(po_lines):
    """True when every PO line has received_qty >= qty."""
    if not po_lines:
        return False
    return all(flt(l.get("received_qty")) >= flt(l.get("qty")) for l in po_lines)


# ── Stock helpers ────────────────────────────────────────────────
def stock_status(current_stock, reorder_level):
    current = flt(current_stock)
    if current <= 0:
        return "Out of Stock"
    if current <= flt(reorder_level):
        return "Low Stock"
    return "In Stock"


def find_stock_shortages(lines, stock_lookup):
    """lines: dicts with item and qty. stock_lookup: item -> current stock.

    Items that appear on more than one line are added up first.
    """
    needed = {}
    for l in lines:
        needed[l["item"]] = needed.get(l["item"], 0.0) + flt(l.get("qty"))

    shortages = []
    for item, qty in needed.items():
        available = flt(stock_lookup.get(item))
        if qty > available:
            shortages.append({"item": item, "needed": qty, "available": available})
    return shortages


# ── Document numbering ───────────────────────────────────────────
def format_document_number(year, count):
    """RVTI convention from the sales invoice sample: YY-#### (example 25-0026)."""
    return f"{int(year) % 100:02d}-{int(count):04d}"

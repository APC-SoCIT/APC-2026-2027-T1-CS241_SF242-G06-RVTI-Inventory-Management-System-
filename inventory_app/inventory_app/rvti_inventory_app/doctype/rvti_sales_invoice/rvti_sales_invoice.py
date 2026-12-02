import frappe
from frappe.model.document import Document
from frappe.utils import flt, now_datetime

from inventory_app.auth import INVOICE_CANCEL_ROLES, INVOICE_ISSUER_ROLES, require_role
from inventory_app.rules import aggregate_quantities, stock_shortfalls
from inventory_app.stock import (
    apply_stock_change, get_available, get_available_many, get_item_name_and_unit, log_stock_entry,
)

# Sales invoice (UC-05). Sales and Accounting are both primary actors.
#   Draft -> Issued (stock checked and deducted) -> Cancelled (stock put back)
# The invoice number comes from the naming series on the form (RVTI-SI-YYYY-####).
# TODO: replace the series with RVTI's real invoice numbering convention once it is confirmed.
DRAFT, ISSUED, CANCELLED = "Draft", "Issued", "Cancelled"


class RVTISalesInvoice(Document):
    def validate(self):
        if self.is_new():
            self.status = DRAFT
        self._validate_items()
        self._calculate_totals()
        self._guard_status_and_content()

    def _validate_items(self):
        if not self.get("items"):
            frappe.throw("Add at least one item to the invoice.")
        seen = set()
        for row in self.items:
            if flt(row.qty) <= 0:
                frappe.throw(f"Row {row.idx}: quantity must be more than zero.")
            if flt(row.unit_price) < 0:
                frappe.throw(f"Row {row.idx}: unit price cannot be negative.")
            if row.item in seen:
                frappe.throw(f"Row {row.idx}: {row.item} is already on this invoice. Combine the quantities in one row.")
            seen.add(row.item)
            row.item_name, row.unit = get_item_name_and_unit(row.item, row.idx)
            if self.status == DRAFT:
                row.available_stock = get_available(row.item)  # shown to the seller; re-checked on issue

    def _calculate_totals(self):
        for row in self.items:
            row.amount = flt(row.qty) * flt(row.unit_price)
        self.total_qty = sum(flt(r.qty) for r in self.items)
        self.total_amount = sum(flt(r.amount) for r in self.items)

    def _signature(self, doc):
        rows = tuple((r.item, flt(r.qty), flt(r.unit_price)) for r in doc.items)
        return (doc.customer, rows)

    def _guard_status_and_content(self):
        before = self.get_doc_before_save()
        if not before or self.flags.status_transition:
            return
        if before.status != self.status:
            frappe.throw("Use the buttons on the invoice to issue or cancel it.")
        if before.status != DRAFT and self._signature(before) != self._signature(self):
            frappe.throw(f"A {before.status} invoice can no longer be edited.")

    # ── Stock check ──────────────────────────────────────────────
    def check_stock(self):
        """Blocks the sale, with a list of what is short, if any item lacks stock."""
        requested = aggregate_quantities((r.item, r.qty) for r in self.items)
        short = stock_shortfalls(requested, get_available_many(requested))
        if short:
            lines = "; ".join(f"{item}: needed {need:g}, available {have:g}" for item, need, have in short)
            frappe.throw(f"Not enough stock to issue this invoice. {lines}")

    # ── Workflow actions ─────────────────────────────────────────
    def _begin(self, roles, allowed, message=None):
        require_role(*roles, message=message)
        self.reload()
        if self.status != allowed:
            frappe.throw(f"This action needs the invoice to be {allowed}. It is {self.status}.")

    def _move_to(self, new_status, **fields):
        self.flags.status_transition = True
        try:
            self.status = new_status
            for key, value in fields.items():
                self.set(key, value)
            self.save()
        finally:
            self.flags.status_transition = False

    @frappe.whitelist()
    def issue_invoice(self):
        """Checks stock, records the invoice as Issued and deducts the stock (UC-05)."""
        self._begin(INVOICE_ISSUER_ROLES, DRAFT, "Only Sales or Accounting can issue an invoice.")
        self._validate_items()
        self.check_stock()

        rows = []
        for item, qty in aggregate_quantities((r.item, r.qty) for r in self.items).items():
            apply_stock_change(item, -qty)  # locks the item row and refuses to go below zero
        for row in self.items:
            rows.append({"item": row.item, "qty": row.qty, "warehouse": self.warehouse, "unit_price": row.unit_price})
        entry = log_stock_entry(
            "Dispatch", rows, reference=self.name, customer=self.customer, remarks=f"Sales invoice {self.name}"
        )
        self._move_to(ISSUED, issued_by=frappe.session.user, issued_on=now_datetime(), stock_entry=entry)

    @frappe.whitelist()
    def cancel_invoice(self, reason=None):
        """Cancels an issued invoice and puts the stock back."""
        self._begin(INVOICE_CANCEL_ROLES, ISSUED, "Only Accounting can cancel an issued invoice.")
        if not (reason or "").strip():
            frappe.throw("Give a reason for cancelling the invoice.")
        rows = []
        for item, qty in aggregate_quantities((r.item, r.qty) for r in self.items).items():
            apply_stock_change(item, qty)
        for row in self.items:
            rows.append({"item": row.item, "qty": row.qty, "warehouse": self.warehouse, "unit_price": row.unit_price})
        log_stock_entry(
            "Adjustment", rows, reference=self.name, inbound=True, customer=self.customer,
            remarks=f"Stock returned: sales invoice {self.name} cancelled",
        )
        self._move_to(
            CANCELLED, cancelled_by=frappe.session.user, cancelled_on=now_datetime(), cancellation_reason=reason.strip()
        )


@frappe.whitelist()
def get_stock(item):
    """Stock availability for the form (Sales can check it without write access to items)."""
    frappe.has_permission("RVTI Item", "read", throw=True)
    return get_available(item)

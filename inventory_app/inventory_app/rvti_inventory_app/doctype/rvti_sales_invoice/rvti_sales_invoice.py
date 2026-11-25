import frappe
from frappe.model.document import Document

from inventory_app.auth import has_rvti_role
from inventory_app.commercial import (
    SI_TRANSITIONS,
    SI_STATUS_ROLES,
    can_transition,
    line_amount,
    total_amount,
    find_stock_shortages,
)
from inventory_app.stock import adjust_stock, get_stock, create_stock_entry


class RVTISalesInvoice(Document):
    def validate(self):
        self.calculate_totals()
        self.validate_status_change()
        # Check stock first. Block the invoice if stock is not enough.
        if self.status in ("Draft", "Issued") and not self.stock_deducted:
            self.check_stock()

    def calculate_totals(self):
        if not self.items:
            frappe.throw("Add at least one item to the invoice.")
        for row in self.items:
            if (row.qty or 0) <= 0:
                frappe.throw(f"Row {row.idx}: quantity must be more than zero.")
            row.amount = line_amount(row.qty, row.rate)
        self.total_amount = total_amount([{"qty": r.qty, "rate": r.rate} for r in self.items])

    def validate_status_change(self):
        before = self.get_doc_before_save()
        old_status = before.status if before else "Draft"
        new_status = self.status or "Draft"

        if self.is_new() and new_status != "Draft":
            frappe.throw("A new invoice must start as Draft.")

        if not can_transition(SI_TRANSITIONS, old_status, new_status):
            frappe.throw(f"An invoice cannot move from {old_status} to {new_status}.")

        if old_status == new_status:
            if old_status != "Draft" and before:
                old_lines = [(r.item, r.qty, r.rate) for r in before.items]
                new_lines = [(r.item, r.qty, r.rate) for r in self.items]
                if old_lines != new_lines:
                    frappe.throw("Items can only be changed while the invoice is a Draft.")
            return

        allowed = SI_STATUS_ROLES.get(new_status, [])
        if not has_rvti_role(*allowed):
            frappe.throw(f"You are not permitted to set an invoice to {new_status}.", frappe.PermissionError)

        if new_status == "Issued":
            self.issued_by = frappe.session.user
            self.issued_on = frappe.utils.now_datetime()

    def check_stock(self):
        lines = [{"item": r.item, "qty": r.qty} for r in self.items]
        lookup = {l["item"]: get_stock(l["item"]) for l in lines}
        shortages = find_stock_shortages(lines, lookup)
        if shortages:
            text = "; ".join(
                f"{s['item']} (needed {s['needed']}, available {s['available']})" for s in shortages
            )
            frappe.throw(f"Not enough stock to issue this invoice: {text}")

    def on_update(self):
        if self.status == "Issued" and not self.stock_deducted:
            self.deduct_stock()
        elif self.status == "Cancelled" and self.stock_deducted:
            self.restore_stock()

    def deduct_stock(self):
        rows = []
        for r in self.items:
            adjust_stock(r.item, -(r.qty or 0))
            rows.append({"item": r.item, "qty": r.qty})
        create_stock_entry(
            "Dispatch",
            rows,
            customer=self.customer,
            reference_doc=self.name,
            remarks=f"Stock deducted for {self.name}",
        )
        frappe.db.set_value("RVTI Sales Invoice", self.name, "stock_deducted", 1)
        self.stock_deducted = 1

    def restore_stock(self):
        rows = []
        for r in self.items:
            adjust_stock(r.item, r.qty or 0)
            rows.append({"item": r.item, "qty": r.qty})
        create_stock_entry(
            "Adjustment",
            rows,
            customer=self.customer,
            reference_doc=self.name,
            remarks=f"Stock restored, {self.name} cancelled",
        )
        frappe.db.set_value("RVTI Sales Invoice", self.name, "stock_deducted", 0)
        self.stock_deducted = 0

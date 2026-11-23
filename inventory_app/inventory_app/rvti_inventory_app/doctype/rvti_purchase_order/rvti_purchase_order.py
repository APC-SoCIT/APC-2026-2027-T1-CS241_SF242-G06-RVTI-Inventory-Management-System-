import frappe
from frappe.model.document import Document

from inventory_app.auth import has_rvti_role
from inventory_app.commercial import (
    PO_TRANSITIONS,
    PO_STATUS_ROLES,
    can_transition,
    line_amount,
    total_amount,
)


class RVTIPurchaseOrder(Document):
    def validate(self):
        self.calculate_totals()
        self.validate_status_change()

    def calculate_totals(self):
        if not self.items:
            frappe.throw("Add at least one item to the purchase order.")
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
            frappe.throw("A new purchase order must start as Draft.")

        if not can_transition(PO_TRANSITIONS, old_status, new_status):
            frappe.throw(f"A purchase order cannot move from {old_status} to {new_status}.")

        if old_status != new_status:
            allowed = PO_STATUS_ROLES.get(new_status, [])
            if not has_rvti_role(*allowed):
                frappe.throw(f"You are not permitted to set a purchase order to {new_status}.", frappe.PermissionError)
            if new_status == "Rejected" and not (self.rejection_reason or "").strip():
                frappe.throw("Enter a rejection reason before rejecting the purchase order.")
            if new_status == "Issued":
                self.approved_by = frappe.session.user
                self.approved_on = frappe.utils.now_datetime()

        # Lines are locked once the order is out of Draft
        if before and old_status != "Draft" and before.get("items") is not None:
            old_lines = [(r.item, r.qty, r.rate) for r in before.items]
            new_lines = [(r.item, r.qty, r.rate) for r in self.items]
            if old_lines != new_lines:
                frappe.throw("Items can only be changed while the purchase order is a Draft.")

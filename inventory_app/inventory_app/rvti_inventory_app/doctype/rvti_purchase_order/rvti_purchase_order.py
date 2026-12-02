import frappe
from frappe.model.document import Document
from frappe.utils import flt, now_datetime

from inventory_app.auth import PO_APPROVER_ROLES, ROLE_PURCHASING, require_role
from inventory_app.rules import po_is_fully_received
from inventory_app.stock import get_item_name_and_unit

# Draft -> Pending Approval -> Issued -> Completed, plus Rejected (UC-04, step 5b).
# Status only changes through the methods below (the form buttons), never by editing the field.
DRAFT, PENDING, ISSUED, COMPLETED, REJECTED = "Draft", "Pending Approval", "Issued", "Completed", "Rejected"


class RVTIPurchaseOrder(Document):
    # ── Validation ───────────────────────────────────────────────
    def validate(self):
        if self.is_new():
            self.status = DRAFT
        self._validate_items()
        self._calculate_totals()
        self._guard_status_and_content()

    def _validate_items(self):
        if not self.get("items"):
            frappe.throw("Add at least one item to the purchase order.")
        seen = set()
        for row in self.items:
            if flt(row.qty) <= 0:
                frappe.throw(f"Row {row.idx}: quantity must be more than zero.")
            if flt(row.unit_price) < 0:
                frappe.throw(f"Row {row.idx}: unit price cannot be negative.")
            if row.item in seen:
                frappe.throw(f"Row {row.idx}: {row.item} is already on this order. Combine the quantities in one row.")
            seen.add(row.item)
            row.item_name, row.unit = get_item_name_and_unit(row.item, row.idx)

    def _calculate_totals(self):
        for row in self.items:
            row.amount = flt(row.qty) * flt(row.unit_price)
        self.total_qty = sum(flt(r.qty) for r in self.items)
        self.total_amount = sum(flt(r.amount) for r in self.items)

    def _signature(self, doc):
        rows = tuple((r.item, flt(r.qty), flt(r.unit_price)) for r in doc.items)
        return (doc.supplier, rows)

    def _guard_status_and_content(self):
        before = self.get_doc_before_save()
        if not before or self.flags.status_transition:
            return
        if before.status != self.status:
            frappe.throw("Use the workflow buttons to change the status of a purchase order.")
        if before.status != DRAFT and self._signature(before) != self._signature(self):
            frappe.throw(f"A {before.status} purchase order can no longer be edited. Only Draft orders can.")

    # ── Workflow actions ─────────────────────────────────────────
    def _move_to(self, new_status, **fields):
        self.flags.status_transition = True
        try:
            self.status = new_status
            for key, value in fields.items():
                self.set(key, value)
            self.save()
        finally:
            self.flags.status_transition = False

    def _begin(self, roles, allowed, message=None):
        """Role check, then reload the order from the database so the status being checked is
        the saved one, not whatever the browser sent, then check the status."""
        require_role(*roles, message=message)
        self.reload()
        if self.status != allowed:
            frappe.throw(f"This action needs the order to be {allowed}. It is {self.status}.")

    @frappe.whitelist()
    def submit_for_approval(self):
        """Draft -> Pending Approval."""
        self._begin((ROLE_PURCHASING,), DRAFT)
        self._move_to(PENDING, submitted_by=frappe.session.user, submitted_on=now_datetime())

    @frappe.whitelist()
    def approve(self):
        """Pending Approval -> Issued. Records who approved and when."""
        self._begin(PO_APPROVER_ROLES, PENDING, "Only the Head of Purchasing can approve a purchase order.")
        self._move_to(ISSUED, approved_by=frappe.session.user, approved_on=now_datetime())

    @frappe.whitelist()
    def reject(self, reason=None):
        """Pending Approval -> Rejected (UC-04 5b). A reason is required."""
        self._begin(PO_APPROVER_ROLES, PENDING, "Only the Head of Purchasing can reject a purchase order.")
        if not (reason or "").strip():
            frappe.throw("Give a reason for rejecting the purchase order.")
        self._move_to(REJECTED, rejected_by=frappe.session.user, rejected_on=now_datetime(), rejection_reason=reason.strip())

    @frappe.whitelist()
    def reopen(self):
        """Rejected -> Draft, so the order can be corrected and sent again."""
        self._begin((ROLE_PURCHASING,), REJECTED)
        self._move_to(DRAFT, submitted_by=None, submitted_on=None, rejected_by=None, rejected_on=None, rejection_reason=None)

    @frappe.whitelist()
    def mark_completed(self):
        """Issued -> Completed by hand, e.g. when the supplier will not deliver the rest.
        Completing happens automatically once a GRN covers every line."""
        self._begin(PO_APPROVER_ROLES, ISSUED, "Only the Head of Purchasing can close a purchase order.")
        self._move_to(COMPLETED, completed_on=now_datetime())


def record_receipt(purchase_order, accepted_by_item):
    """Called when a GRN is acknowledged: adds the accepted quantities to the PO lines and
    completes the PO once every line is fully received. Returns the PO's new status."""
    po = frappe.get_doc("RVTI Purchase Order", purchase_order)
    for row in po.items:
        row.received_qty = flt(row.received_qty) + flt(accepted_by_item.get(row.item))
    po.flags.status_transition = True
    if po.status == ISSUED and po_is_fully_received((r.qty, r.received_qty) for r in po.items):
        po.status = COMPLETED
        po.completed_on = now_datetime()
    po.save(ignore_permissions=True)
    return po.status

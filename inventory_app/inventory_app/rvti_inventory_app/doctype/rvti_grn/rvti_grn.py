import frappe
from frappe.model.document import Document
from frappe.utils import flt, now_datetime

from inventory_app.auth import GRN_ACKNOWLEDGER_ROLES, ROLE_PURCHASING, require_role
from inventory_app.rules import compare_delivery_line, validate_delivery_line
from inventory_app.rvti_inventory_app.doctype.rvti_purchase_order.rvti_purchase_order import record_receipt
from inventory_app.stock import apply_stock_change, get_item_name_and_unit, log_stock_entry

# Goods Received Note (UC-02).
#   Draft -> Pending Acknowledgment -> Acknowledged   (or Cancelled before acknowledgment)
# The Head of Purchasing acknowledges the GRN, not Warehousing. Stock only goes up at that
# moment, and only by the accepted quantities.
DRAFT, PENDING, ACKNOWLEDGED, CANCELLED = "Draft", "Pending Acknowledgment", "Acknowledged", "Cancelled"
RESOLUTIONS = ("Confirmed as Delivered", "Resolved with Supplier")


class RVTIGRN(Document):
    # ── Validation and the automatic comparison ──────────────────
    def validate(self):
        if self.is_new():
            self.status = DRAFT
            self.stock_updated = 0
        if not self.received_on:
            self.received_on = now_datetime()
        if not self.purchase_order:
            frappe.throw("Select the purchase order this delivery is for.")
        po = frappe.get_doc("RVTI Purchase Order", self.purchase_order)
        self.supplier = po.supplier
        if self.status == DRAFT and po.status != "Issued":
            frappe.throw(f"Purchase order {po.name} is {po.status}. Goods can only be received against an Issued order.")
        self._guard_status_and_content()
        if self.status in (DRAFT, PENDING):
            self.compare_with_po(po)

    def compare_with_po(self, po=None):
        """Fills ordered/outstanding/accepted and the mismatch flag from the purchase order.
        Always recomputed on the server, so nothing typed in the browser can hide a mismatch."""
        po = po or frappe.get_doc("RVTI Purchase Order", self.purchase_order)
        lines = {r.item: r for r in po.items}
        if not self.get("items"):
            frappe.throw("Add the delivered items.")
        seen, summaries, total_received = set(), [], 0.0
        for row in self.items:
            if row.item not in lines:
                frappe.throw(f"Row {row.idx}: {row.item} is not on purchase order {po.name}.")
            if row.item in seen:
                frappe.throw(f"Row {row.idx}: {row.item} is already on this GRN. Combine it in one row.")
            seen.add(row.item)
            error = validate_delivery_line(row.received_qty, row.rejected_qty)
            if error:
                frappe.throw(f"Row {row.idx}: {error}")

            po_line = lines[row.item]
            result = compare_delivery_line(
                po_line.qty, po_line.received_qty, row.received_qty, row.rejected_qty, row.condition
            )
            row.item_name, row.unit = get_item_name_and_unit(row.item, row.idx)
            row.ordered_qty = flt(po_line.qty)
            row.previously_received = flt(po_line.received_qty)
            row.outstanding_qty = result["outstanding"]
            row.accepted_qty = result["accepted"]
            row.discrepancy = result["summary"]
            total_received += flt(row.received_qty)
            if result["flags"]:
                summaries.append(f"{row.item}: {result['summary']}")
        if total_received <= 0:
            frappe.throw("Enter the received quantity for at least one item.")
        self.has_mismatch = 1 if summaries else 0
        self.mismatch_summary = "\n".join(summaries)

    def _signature(self, doc):
        rows = tuple((r.item, flt(r.received_qty), flt(r.rejected_qty), r.condition) for r in doc.items)
        return (doc.purchase_order, doc.warehouse, rows)

    def _guard_status_and_content(self):
        before = self.get_doc_before_save()
        if not before or self.flags.status_transition:
            return
        if before.status != self.status:
            frappe.throw("Use the workflow buttons to change the status of a GRN.")
        if before.status != DRAFT and self._signature(before) != self._signature(self):
            frappe.throw(f"A {before.status} GRN can no longer be edited.")

    # ── Workflow actions ─────────────────────────────────────────
    def _begin(self, roles, allowed, message=None):
        """Role check, then reload from the database so the saved status is what is checked."""
        require_role(*roles, message=message)
        self.reload()
        if self.status not in allowed:
            frappe.throw(f"This action needs the GRN to be {' or '.join(allowed)}. It is {self.status}.")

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
    def submit_for_acknowledgment(self):
        """Draft -> Pending Acknowledgment. The mismatch check is final from here."""
        self._begin((ROLE_PURCHASING,), (DRAFT,))
        self.compare_with_po()
        self._move_to(PENDING)

    @frappe.whitelist()
    def cancel_grn(self):
        """Cancels a GRN that has not been acknowledged yet. Nothing was added to stock."""
        self._begin((ROLE_PURCHASING,), (DRAFT, PENDING))
        self._move_to(CANCELLED)

    @frappe.whitelist()
    def acknowledge(self, resolution=None, resolution_notes=None):
        """Head of Purchasing signs off: the mismatch (if any) is confirmed or resolved, the GRN
        is stamped, the PO is updated and stock goes up by the accepted quantities."""
        self._begin(GRN_ACKNOWLEDGER_ROLES, (PENDING,), "Only the Head of Purchasing can acknowledge a GRN.")

        po = frappe.get_doc("RVTI Purchase Order", self.purchase_order)
        if po.status != "Issued":
            frappe.throw(f"Purchase order {po.name} is {po.status}, so this delivery cannot be received against it.")

        # Re-check against the PO as it is now. Another GRN may have been acknowledged since
        # this one was entered, which changes what is still outstanding.
        old_summary = self.mismatch_summary or ""
        self.compare_with_po(po)
        if (self.mismatch_summary or "") != old_summary:
            self.flags.status_transition = True
            self.save()
            frappe.db.commit()
            frappe.throw(
                "The purchase order changed since this GRN was entered, so the delivery check was "
                "refreshed. Review the mismatch and acknowledge again."
            )

        if self.has_mismatch:
            if resolution not in RESOLUTIONS:
                frappe.throw("Choose how the mismatch is handled: " + " or ".join(RESOLUTIONS) + ".")
            if not (resolution_notes or "").strip():
                frappe.throw("Write a short note on how the mismatch was handled.")
            self.resolution, self.resolution_notes = resolution, resolution_notes.strip()
        else:
            self.resolution = self.resolution_notes = None

        accepted = {}
        rows = []
        for row in self.items:
            qty = flt(row.accepted_qty)
            if qty > 0:
                apply_stock_change(row.item, qty)
                accepted[row.item] = accepted.get(row.item, 0.0) + qty
                rows.append({
                    "item": row.item, "qty": qty, "warehouse": self.warehouse,
                    "unit_price": frappe.db.get_value("RVTI Item", row.item, "unit_price"),
                })
        entry = None
        if rows:
            entry = log_stock_entry(
                "Receipt", rows, reference=self.name, supplier=self.supplier,
                remarks=f"Goods received against {self.purchase_order}",
            )
        record_receipt(self.purchase_order, accepted)

        self._move_to(
            ACKNOWLEDGED, acknowledged_by=frappe.session.user, acknowledged_on=now_datetime(),
            stock_updated=1 if rows else 0, stock_entry=entry,
        )


@frappe.whitelist()
def get_po_items(purchase_order):
    """Rows to prefill a new GRN from an Issued purchase order: only lines that still have
    quantity outstanding. Received defaults to the outstanding quantity; the person entering
    the GRN changes it to what actually arrived."""
    frappe.has_permission("RVTI Purchase Order", "read", purchase_order, throw=True)
    po = frappe.get_doc("RVTI Purchase Order", purchase_order)
    if po.status != "Issued":
        frappe.throw(f"Purchase order {po.name} is {po.status}. Goods can only be received against an Issued order.")
    rows = []
    for line in po.items:
        outstanding = max(flt(line.qty) - flt(line.received_qty), 0.0)
        if outstanding <= 0:
            continue
        rows.append({
            "item": line.item, "item_name": line.item_name, "unit": line.unit,
            "ordered_qty": flt(line.qty), "previously_received": flt(line.received_qty),
            "outstanding_qty": outstanding, "received_qty": outstanding, "rejected_qty": 0,
            "accepted_qty": outstanding, "condition": "Good", "discrepancy": "",
        })
    return {"supplier": po.supplier, "items": rows}

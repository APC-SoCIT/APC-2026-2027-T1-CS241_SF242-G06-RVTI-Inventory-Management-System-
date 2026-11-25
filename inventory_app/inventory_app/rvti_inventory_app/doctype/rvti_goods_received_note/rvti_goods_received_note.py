import frappe
from frappe.model.document import Document

from inventory_app.auth import has_rvti_role
from inventory_app.commercial import (
    GRN_RESOLUTIONS,
    GRN_TRANSITIONS,
    GRN_STATUS_ROLES,
    can_transition,
    compare_grn_line,
    summarize_grn,
    po_fully_received,
)
from inventory_app.stock import adjust_stock, create_stock_entry


@frappe.whitelist()
def get_po_items(purchase_order):
    """Rows to prefill a GRN: what is still outstanding on the PO."""
    po = frappe.get_doc("RVTI Purchase Order", purchase_order)
    rows = []
    for r in po.items:
        outstanding = (r.qty or 0) - (r.received_qty or 0)
        if outstanding <= 0:
            continue
        rows.append({
            "po_item": r.name,
            "item": r.item,
            "item_name": r.item_name,
            "unit": r.unit,
            "ordered_qty": r.qty,
            "previously_received": r.received_qty or 0,
            "received_qty": outstanding,
            "rejected_qty": 0,
            "condition": "Good",
        })
    return rows


class RVTIGoodsReceivedNote(Document):
    def validate(self):
        self.validate_purchase_order()
        self.compare_with_po()
        self.validate_status_change()

    def validate_purchase_order(self):
        po_status = frappe.db.get_value("RVTI Purchase Order", self.purchase_order, "status")
        before = self.get_doc_before_save()
        already_acknowledged = before and before.status == "Acknowledged"
        if po_status != "Issued" and not already_acknowledged:
            frappe.throw(f"Purchase order {self.purchase_order} is {po_status}. Only Issued orders can receive goods.")

    def compare_with_po(self):
        """Compare delivered quantities with the PO and flag discrepancies."""
        if self.status == "Acknowledged" and self.stock_posted:
            return  # signed off already, keep the saved figures

        po = frappe.get_doc("RVTI Purchase Order", self.purchase_order)
        po_lines = {r.name: r for r in po.items}

        lines = []
        for row in self.items:
            po_line = po_lines.get(row.po_item)
            if not po_line:
                frappe.throw(f"Row {row.idx}: {row.item} is not on purchase order {self.purchase_order}.")
            if (row.received_qty or 0) < 0 or (row.rejected_qty or 0) < 0:
                frappe.throw(f"Row {row.idx}: quantities cannot be negative.")
            if (row.rejected_qty or 0) > (row.received_qty or 0):
                frappe.throw(f"Row {row.idx}: rejected quantity is more than the received quantity.")
            if (row.rejected_qty or 0) > 0 and (row.condition or "Good") == "Good":
                frappe.throw(f"Row {row.idx}: set the condition of the rejected units (Damaged, Wrong Item or Other).")

            result = compare_grn_line(
                po_line.qty, po_line.received_qty, row.received_qty, row.rejected_qty, row.condition
            )
            row.ordered_qty = po_line.qty
            row.previously_received = po_line.received_qty or 0
            row.accepted_qty = result["accepted_qty"]
            row.returned_qty = result["returned_qty"]
            row.discrepancy = result["discrepancy"]
            lines.append({"item": row.item, "item_name": row.item_name, "discrepancy": row.discrepancy})

        has_issue, summary = summarize_grn(lines)
        self.has_discrepancy = 1 if has_issue else 0
        self.discrepancy_summary = summary

    def validate_status_change(self):
        before = self.get_doc_before_save()
        old_status = before.status if before else "Draft"
        new_status = self.status or "Draft"

        if self.is_new() and new_status != "Draft":
            frappe.throw("A new GRN must start as Draft.")

        if not can_transition(GRN_TRANSITIONS, old_status, new_status):
            frappe.throw(f"A GRN cannot move from {old_status} to {new_status}.")

        if old_status == new_status:
            return

        allowed = GRN_STATUS_ROLES.get(new_status, [])
        if not has_rvti_role(*allowed):
            frappe.throw(f"You are not permitted to set a GRN to {new_status}.", frappe.PermissionError)

        if new_status == "Acknowledged":
            if self.has_discrepancy:
                if self.resolution not in GRN_RESOLUTIONS:
                    frappe.throw("This delivery has a mismatch. The Head of Purchasing must pick a resolution before sign-off.")
                if not (self.discrepancy_note or "").strip():
                    frappe.throw("This delivery has a mismatch. Record a discrepancy note before sign-off.")
            self.acknowledged_by = frappe.session.user
            self.acknowledged_on = frappe.utils.now_datetime()

    def on_update(self):
        if self.status == "Acknowledged" and not self.stock_posted:
            self.post_to_stock()

    def post_to_stock(self):
        """Add accepted quantities to stock and update the linked PO."""
        po = frappe.get_doc("RVTI Purchase Order", self.purchase_order)
        po_lines = {r.name: r for r in po.items}

        stock_rows = []
        for row in self.items:
            accepted = row.accepted_qty or 0
            if accepted <= 0:
                continue
            adjust_stock(row.item, accepted)
            po_line = po_lines[row.po_item]
            po_line.received_qty = (po_line.received_qty or 0) + accepted
            stock_rows.append({"item": row.item, "qty": accepted, "to_warehouse": self.warehouse})

        if stock_rows:
            create_stock_entry(
                "Receipt",
                stock_rows,
                supplier=self.supplier,
                reference_doc=self.name,
                remarks=f"Stock received from {self.name}",
            )

        if po_fully_received([{"qty": r.qty, "received_qty": r.received_qty} for r in po.items]):
            po.status = "Completed"

        po.flags.ignore_permissions = True
        po.save()

        frappe.db.set_value("RVTI Goods Received Note", self.name, "stock_posted", 1)
        self.stock_posted = 1

# Copyright (c) 2026, Reise Verkaufe Traders, Incorporated (RVTI)
# rvti_stock_entry.py — Stock Movement Transaction Logic
#
# Handles three core transaction types on submit/cancel:
#   • Material Receipt  — inflow from supplier into a warehouse
#   • Material Issue    — outflow from a warehouse to a project/customer
#   • Stock Transfer    — movement between two RVTI warehouses
#   • Adjustment        — manual correction (positive or negative)

import frappe
from frappe import _
from frappe.model.document import Document


class RVTIStockEntry(Document):

    # ──────────────────────────────────────────────────────────────
    # VALIDATION (runs on Save / before Submit)
    # ──────────────────────────────────────────────────────────────

    def validate(self):
        self._validate_items_not_empty()
        self._validate_warehouses()
        self._validate_quantities()
        self._compute_totals()

    def _validate_items_not_empty(self):
        """At least one item row is required."""
        if not self.items:
            frappe.throw(_("You must add at least one item row."))

    def _validate_warehouses(self):
        """
        Enforce warehouse requirements per entry type:
          Material Receipt  → each row needs to_warehouse
          Material Issue    → each row needs from_warehouse
          Stock Transfer    → each row needs both
          Adjustment        → each row needs either from or to warehouse
        """
        for row in self.items:
            label = f"Row {row.idx} ({row.item})"

            if self.entry_type == "Material Receipt":
                if not row.to_warehouse:
                    frappe.throw(
                        _("{0}: To Warehouse is required for Material Receipt.").format(label)
                    )

            elif self.entry_type == "Material Issue":
                if not row.from_warehouse:
                    frappe.throw(
                        _("{0}: From Warehouse is required for Material Issue.").format(label)
                    )

            elif self.entry_type == "Stock Transfer":
                if not row.from_warehouse:
                    frappe.throw(
                        _("{0}: From Warehouse is required for Stock Transfer.").format(label)
                    )
                if not row.to_warehouse:
                    frappe.throw(
                        _("{0}: To Warehouse is required for Stock Transfer.").format(label)
                    )
                if row.from_warehouse == row.to_warehouse:
                    frappe.throw(
                        _("{0}: From and To Warehouse cannot be the same for Stock Transfer.").format(label)
                    )

            elif self.entry_type == "Adjustment":
                if not row.from_warehouse and not row.to_warehouse:
                    frappe.throw(
                        _("{0}: At least one warehouse (From or To) is required for Adjustment.").format(label)
                    )

    def _validate_quantities(self):
        """Every item row must have a quantity greater than zero."""
        for row in self.items:
            if not row.qty or row.qty <= 0:
                frappe.throw(
                    _("Row {0} ({1}): Quantity must be greater than zero.").format(row.idx, row.item)
                )

    def _compute_totals(self):
        """
        Compute line-level total_value and parent-level summary fields.
        For each line:
          • If rate > 0, total_value = qty × rate
          • Otherwise, total_value = qty × item's moving_avg_cost
        """
        self.total_qty = 0.0
        self.total_value = 0.0

        for row in self.items:
            rate = row.rate or 0.0

            if rate <= 0:
                # Fall back to the item's current moving average cost
                item_doc = frappe.get_cached_doc("RVTI Item", row.item)
                rate = item_doc.moving_avg_cost or item_doc.standard_cost or 0.0

            row.total_value = row.qty * rate
            self.total_qty += row.qty
            self.total_value += row.total_value

    # ──────────────────────────────────────────────────────────────
    # ON SUBMIT — Apply stock movements
    # ──────────────────────────────────────────────────────────────

    def on_submit(self):
        self.status = "Submitted"

        if self.entry_type == "Material Receipt":
            self._apply_material_receipt()
        elif self.entry_type == "Material Issue":
            self._apply_material_issue()
        elif self.entry_type == "Stock Transfer":
            self._apply_stock_transfer()
        elif self.entry_type == "Adjustment":
            self._apply_adjustment()

    def _apply_material_receipt(self):
        """
        Material Receipt — Inflow from supplier.
        For each item row: increase current_stock by qty.
        """
        for row in self.items:
            item_doc = frappe.get_doc("RVTI Item", row.item)
            item_doc.current_stock = (item_doc.current_stock or 0.0) + row.qty
            item_doc.save(ignore_permissions=True)

    def _apply_material_issue(self):
        """
        Material Issue — Outflow to a project or customer.
        For each item row: verify sufficient stock in the specific
        source warehouse, then deduct from aggregate.
        """
        from inventory_app.stock_utils import get_warehouse_qty

        for row in self.items:
            item_doc = frappe.get_doc("RVTI Item", row.item)

            # Per-warehouse availability check
            wh_qty = get_warehouse_qty(row.item, row.from_warehouse)
            if wh_qty < row.qty:
                frappe.throw(
                    _("Row {0}: Insufficient stock for {1} in {2}. "
                      "Available in warehouse: {3}, Requested: {4}").format(
                        row.idx, item_doc.item_name, row.from_warehouse,
                        wh_qty, row.qty
                    )
                )

            # Also check aggregate (safety net)
            available = item_doc.current_stock or 0.0
            if available < row.qty:
                frappe.throw(
                    _("Row {0}: Insufficient total stock for {1}. "
                      "Available: {2}, Requested: {3}").format(
                        row.idx, item_doc.item_name, available, row.qty
                    )
                )

            item_doc.current_stock = available - row.qty
            item_doc.save(ignore_permissions=True)

    def _apply_stock_transfer(self):
        """
        Stock Transfer — Move items between two RVTI warehouses.
        Validates that the source warehouse has sufficient per-warehouse
        stock. The aggregate current_stock on the item master stays
        unchanged (same total, different location).
        """
        from inventory_app.stock_utils import get_warehouse_qty

        for row in self.items:
            item_doc = frappe.get_doc("RVTI Item", row.item)

            # Per-warehouse source check
            wh_qty = get_warehouse_qty(row.item, row.from_warehouse)
            if wh_qty < row.qty:
                frappe.throw(
                    _("Row {0}: Insufficient stock for {1} in {2}. "
                      "Available in warehouse: {3}, Requested: {4}").format(
                        row.idx, item_doc.item_name, row.from_warehouse,
                        wh_qty, row.qty
                    )
                )
            # Net current_stock unchanged for transfers (same company, different warehouse)

    def _apply_adjustment(self):
        """
        Adjustment — Manual stock correction.
          • to_warehouse only   → positive adjustment (add stock)
          • from_warehouse only → negative adjustment (remove stock)
          • both                → treated like a transfer (net zero)
        """
        for row in self.items:
            item_doc = frappe.get_doc("RVTI Item", row.item)
            current = item_doc.current_stock or 0.0

            if row.to_warehouse and not row.from_warehouse:
                # Positive adjustment (found extra stock, opening balance, etc.)
                item_doc.current_stock = current + row.qty

            elif row.from_warehouse and not row.to_warehouse:
                # Negative adjustment (damaged, lost, written off)
                if current < row.qty:
                    frappe.throw(
                        _("Row {0}: Cannot adjust down {1} by {2}. "
                          "Current stock is only {3}.").format(
                            row.idx, item_doc.item_name, row.qty, current
                        )
                    )
                item_doc.current_stock = current - row.qty

            else:
                # Both warehouses specified — net zero transfer-style adjustment
                if current < row.qty:
                    frappe.throw(
                        _("Row {0}: Insufficient stock for {1} adjustment. "
                          "Available: {2}, Requested: {3}").format(
                            row.idx, item_doc.item_name, current, row.qty
                        )
                    )
                # Net zero — no change to aggregate stock

            item_doc.save(ignore_permissions=True)

    # ──────────────────────────────────────────────────────────────
    # ON CANCEL — Reverse stock movements
    # ──────────────────────────────────────────────────────────────

    def on_cancel(self):
        self.status = "Cancelled"

        if self.entry_type == "Material Receipt":
            self._reverse_material_receipt()
        elif self.entry_type == "Material Issue":
            self._reverse_material_issue()
        elif self.entry_type == "Stock Transfer":
            pass  # Transfer does not change aggregate stock — nothing to reverse
        elif self.entry_type == "Adjustment":
            self._reverse_adjustment()

    def _reverse_material_receipt(self):
        """Cancel a receipt → deduct the quantities that were added."""
        for row in self.items:
            item_doc = frappe.get_doc("RVTI Item", row.item)
            item_doc.current_stock = max(0, (item_doc.current_stock or 0.0) - row.qty)
            item_doc.save(ignore_permissions=True)

    def _reverse_material_issue(self):
        """Cancel an issue → restore the quantities that were deducted."""
        for row in self.items:
            item_doc = frappe.get_doc("RVTI Item", row.item)
            item_doc.current_stock = (item_doc.current_stock or 0.0) + row.qty
            item_doc.save(ignore_permissions=True)

    def _reverse_adjustment(self):
        """Cancel an adjustment → undo whatever the adjustment did."""
        for row in self.items:
            item_doc = frappe.get_doc("RVTI Item", row.item)
            current = item_doc.current_stock or 0.0

            if row.to_warehouse and not row.from_warehouse:
                # Was a positive adjustment — reverse by subtracting
                item_doc.current_stock = max(0, current - row.qty)

            elif row.from_warehouse and not row.to_warehouse:
                # Was a negative adjustment — reverse by adding back
                item_doc.current_stock = current + row.qty

            # Both warehouses = net zero, nothing to reverse

            item_doc.save(ignore_permissions=True)

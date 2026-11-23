# Copyright (c) 2026, Reise Verkaufe Traders, Incorporated (RVTI)
# rvti_stock_entry.py — Stock Movement & Moving Average Costing Logic
#
# Handles core stock transactions and PAS 2 weighted moving average costing:
#   • Material Receipt  — Inflow from supplier; recalculates moving average unit cost
#   • Material Issue    — Outflow to project/customer; issues at moving average cost
#   • Stock Transfer    — Inter-warehouse movement; preserves unit cost & total value
#   • Adjustment        — Discrepancy reconciliation with valuation sync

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
          Stock Transfer    → each row needs both (and cannot be identical)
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
        Compute line-level total_value and parent-level summary totals.
        - Material Receipt: uses row.rate (purchase cost). If 0, falls back to item's moving_avg_cost.
        - Material Issue & Transfer: rate is automatically pegged to current moving_avg_cost.
        - Adjustment: uses specified rate or falls back to item's moving_avg_cost.
        """
        self.total_qty = 0.0
        self.total_value = 0.0

        for row in self.items:
            item_doc = frappe.get_cached_doc("RVTI Item", row.item)
            current_cost = item_doc.moving_avg_cost or item_doc.standard_cost or 0.0

            if self.entry_type == "Material Receipt":
                # If explicit purchase rate is provided (> 0), keep it; otherwise fall back to current cost
                rate = float(row.rate) if (row.rate and float(row.rate) > 0) else current_cost
                row.rate = rate
            elif self.entry_type in ("Material Issue", "Stock Transfer"):
                # Outflows and transfers occur at current moving average cost
                rate = current_cost
                row.rate = rate
            else:
                # Adjustment
                rate = float(row.rate) if (row.rate and float(row.rate) > 0) else current_cost
                row.rate = rate

            row.total_value = round(row.qty * rate, 2)
            self.total_qty += row.qty
            self.total_value += row.total_value

        self.total_value = round(self.total_value, 2)

    # ──────────────────────────────────────────────────────────────
    # ON SUBMIT — Apply stock movements & Moving Average Costing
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
        Recalculates the Weighted Moving Average Cost:
            New Moving Avg = [(Current Qty × Current Avg Cost) + (Received Qty × Receipt Rate)] / (Current Qty + Received Qty)
        And updates total inventory valuation.
        """
        for row in self.items:
            item_doc = frappe.get_doc("RVTI Item", row.item)
            current_qty = float(item_doc.current_stock or 0.0)
            current_cost = float(item_doc.moving_avg_cost or item_doc.standard_cost or 0.0)

            received_qty = float(row.qty or 0.0)
            receipt_rate = float(row.rate) if (row.rate and float(row.rate) > 0) else current_cost

            new_qty = current_qty + received_qty

            if new_qty > 0:
                total_cost_pool = (current_qty * current_cost) + (received_qty * receipt_rate)
                new_avg_cost = total_cost_pool / new_qty
                item_doc.moving_avg_cost = round(new_avg_cost, 4)
            else:
                item_doc.moving_avg_cost = round(receipt_rate, 4)

            item_doc.current_stock = new_qty
            item_doc.total_inventory_value = round(new_qty * item_doc.moving_avg_cost, 2)
            item_doc.save(ignore_permissions=True)

    def _apply_material_issue(self):
        """
        Material Issue — Outflow to a project or customer.
        Validates sufficient stock in the specified source warehouse,
        deducts quantity at current moving average cost, and updates valuation.
        """
        from inventory_app.stock_utils import get_warehouse_qty

        for row in self.items:
            item_doc = frappe.get_doc("RVTI Item", row.item)

            # Check warehouse availability
            wh_qty = get_warehouse_qty(row.item, row.from_warehouse)
            if wh_qty < row.qty:
                frappe.throw(
                    _("Row {0}: Insufficient stock for {1} in {2}. "
                      "Available in warehouse: {3}, Requested: {4}").format(
                        row.idx, item_doc.item_name, row.from_warehouse,
                        wh_qty, row.qty
                    )
                )

            available = float(item_doc.current_stock or 0.0)
            if available < row.qty:
                frappe.throw(
                    _("Row {0}: Insufficient total stock for {1}. "
                      "Available: {2}, Requested: {3}").format(
                        row.idx, item_doc.item_name, available, row.qty
                    )
                )

            new_qty = available - row.qty
            item_doc.current_stock = new_qty
            # Unit moving average cost stays constant during an issue; total value decreases proportionally
            item_doc.total_inventory_value = round(new_qty * float(item_doc.moving_avg_cost or 0.0), 2)
            item_doc.save(ignore_permissions=True)

    def _apply_stock_transfer(self):
        """
        Stock Transfer — Move items between two RVTI warehouses.
        Validates source warehouse availability. Aggregate current_stock,
        moving average cost, and total inventory value remain unchanged.
        """
        from inventory_app.stock_utils import get_warehouse_qty

        for row in self.items:
            item_doc = frappe.get_doc("RVTI Item", row.item)

            wh_qty = get_warehouse_qty(row.item, row.from_warehouse)
            if wh_qty < row.qty:
                frappe.throw(
                    _("Row {0}: Insufficient stock for {1} in {2}. "
                      "Available in warehouse: {3}, Requested: {4}").format(
                        row.idx, item_doc.item_name, row.from_warehouse,
                        wh_qty, row.qty
                    )
                )
            # Net aggregate stock and moving average cost unchanged

    def _apply_adjustment(self):
        """
        Adjustment — Manual inventory reconciliation.
        - Positive adjustment (to_warehouse only): increases stock, recalculates moving average if rate provided.
        - Negative adjustment (from_warehouse only): decreases stock, preserves unit moving average cost.
        """
        for row in self.items:
            item_doc = frappe.get_doc("RVTI Item", row.item)
            current_qty = float(item_doc.current_stock or 0.0)
            current_cost = float(item_doc.moving_avg_cost or item_doc.standard_cost or 0.0)

            if row.to_warehouse and not row.from_warehouse:
                # Positive stock adjustment (e.g. inventory count surplus)
                adj_qty = float(row.qty)
                adj_rate = float(row.rate) if (row.rate and float(row.rate) > 0) else current_cost
                new_qty = current_qty + adj_qty

                if new_qty > 0:
                    new_avg = ((current_qty * current_cost) + (adj_qty * adj_rate)) / new_qty
                    item_doc.moving_avg_cost = round(new_avg, 4)

                item_doc.current_stock = new_qty
                item_doc.total_inventory_value = round(new_qty * item_doc.moving_avg_cost, 2)

            elif row.from_warehouse and not row.to_warehouse:
                # Negative stock adjustment (e.g. spoilage, damage, shrinkage)
                if current_qty < row.qty:
                    frappe.throw(
                        _("Row {0}: Cannot adjust down {1} by {2}. Current stock is only {3}.").format(
                            row.idx, item_doc.item_name, row.qty, current_qty
                        )
                    )
                new_qty = current_qty - float(row.qty)
                item_doc.current_stock = new_qty
                item_doc.total_inventory_value = round(new_qty * current_cost, 2)

            item_doc.save(ignore_permissions=True)

    # ──────────────────────────────────────────────────────────────
    # ON CANCEL — Reverse movements and unwind Moving Average Cost
    # ──────────────────────────────────────────────────────────────

    def on_cancel(self):
        self.status = "Cancelled"

        if self.entry_type == "Material Receipt":
            self._reverse_material_receipt()
        elif self.entry_type == "Material Issue":
            self._reverse_material_issue()
        elif self.entry_type == "Stock Transfer":
            pass
        elif self.entry_type == "Adjustment":
            self._reverse_adjustment()

    def _reverse_material_receipt(self):
        """
        Cancel Material Receipt — Unwinds received quantity and recalculates prior moving average cost:
            Prior Cost = [(Current Qty × Current Avg Cost) - (Receipt Qty × Receipt Rate)] / (Current Qty - Receipt Qty)
        """
        for row in self.items:
            item_doc = frappe.get_doc("RVTI Item", row.item)
            current_qty = float(item_doc.current_stock or 0.0)
            current_cost = float(item_doc.moving_avg_cost or item_doc.standard_cost or 0.0)
            rec_qty = float(row.qty or 0.0)
            rec_rate = float(row.rate) if (row.rate and float(row.rate) > 0) else current_cost

            remaining_qty = max(0.0, current_qty - rec_qty)

            if remaining_qty > 0:
                prior_cost_pool = (current_qty * current_cost) - (rec_qty * rec_rate)
                prior_avg_cost = max(0.0, prior_cost_pool / remaining_qty)
                item_doc.moving_avg_cost = round(prior_avg_cost, 4)
            else:
                # Reset to standard cost if all inventory received has been reversed
                item_doc.moving_avg_cost = float(item_doc.standard_cost or 0.0)

            item_doc.current_stock = remaining_qty
            item_doc.total_inventory_value = round(remaining_qty * item_doc.moving_avg_cost, 2)
            item_doc.save(ignore_permissions=True)

    def _reverse_material_issue(self):
        """Cancel Material Issue — Restores issued quantity at the same moving average cost."""
        for row in self.items:
            item_doc = frappe.get_doc("RVTI Item", row.item)
            new_qty = float(item_doc.current_stock or 0.0) + float(row.qty or 0.0)
            item_doc.current_stock = new_qty
            item_doc.total_inventory_value = round(new_qty * float(item_doc.moving_avg_cost or 0.0), 2)
            item_doc.save(ignore_permissions=True)

    def _reverse_adjustment(self):
        """Cancel Adjustment — Undoes stock adjustment and restores inventory balance."""
        for row in self.items:
            item_doc = frappe.get_doc("RVTI Item", row.item)
            current_qty = float(item_doc.current_stock or 0.0)
            current_cost = float(item_doc.moving_avg_cost or item_doc.standard_cost or 0.0)

            if row.to_warehouse and not row.from_warehouse:
                new_qty = max(0.0, current_qty - float(row.qty))
                item_doc.current_stock = new_qty
                item_doc.total_inventory_value = round(new_qty * current_cost, 2)
            elif row.from_warehouse and not row.to_warehouse:
                new_qty = current_qty + float(row.qty)
                item_doc.current_stock = new_qty
                item_doc.total_inventory_value = round(new_qty * current_cost, 2)

            item_doc.save(ignore_permissions=True)

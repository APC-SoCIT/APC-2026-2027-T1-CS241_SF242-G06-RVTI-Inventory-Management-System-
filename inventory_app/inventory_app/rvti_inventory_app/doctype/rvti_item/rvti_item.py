# Copyright (c) 2026, RVTI Inventory Management System
import frappe
from frappe.model.document import Document


class RVTIItem(Document):

    def validate(self):
        self._validate_costs()
        self._update_status()
        self._update_valuation()

    def _validate_costs(self):
        """Standard Cost and Unit Price must be non-negative."""
        if self.standard_cost is None:
            self.standard_cost = 0.0
        if self.moving_avg_cost is None:
            self.moving_avg_cost = self.standard_cost or 0.0
        if self.standard_cost < 0:
            frappe.throw("Standard Cost cannot be negative.")
        if self.unit_price < 0:
            frappe.throw("Unit Price cannot be negative.")

    def _update_status(self):
        """
        Auto-derive inventory status from current_stock vs reorder_level.
        Called on validate so the status is always consistent on save.
        """
        stock = self.current_stock or 0.0
        reorder = self.reorder_level or 0.0

        if stock <= 0:
            self.status = "Out of Stock"
        elif stock <= reorder:
            self.status = "Low Stock"
        else:
            self.status = "In Stock"

    def _update_valuation(self):
        """
        Auto-derive total inventory valuation at moving average cost:
            Total Inventory Value = Current Stock × Moving Average Cost
        """
        stock = self.current_stock or 0.0
        cost = self.moving_avg_cost if (self.moving_avg_cost is not None and self.moving_avg_cost > 0) else (self.standard_cost or 0.0)
        self.total_inventory_value = round(stock * cost, 2)

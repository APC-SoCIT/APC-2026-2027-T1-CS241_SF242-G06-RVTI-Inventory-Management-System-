# Copyright (c) 2026, Reise Verkaufe Traders, Incorporated (RVTI)
# rvti_item.py — Inventory Item Controller with PAS 2 Valuation & LCNRV Engine

import frappe
from frappe.model.document import Document


class RVTIItem(Document):

    def validate(self):
        self._validate_costs()
        self._update_status()
        self._update_valuation()

    def _validate_costs(self):
        """Standard Cost, Unit Price, and Estimated Selling Cost must be non-negative."""
        if self.standard_cost is None:
            self.standard_cost = 0.0
        if self.moving_avg_cost is None:
            self.moving_avg_cost = self.standard_cost or 0.0
        if self.estimated_selling_cost is None:
            self.estimated_selling_cost = 0.0

        if self.standard_cost < 0:
            frappe.throw("Standard Cost cannot be negative.")
        if self.unit_price < 0:
            frappe.throw("Unit Price cannot be negative.")
        if self.estimated_selling_cost < 0:
            frappe.throw("Estimated Selling Cost cannot be negative.")

    def _update_status(self):
        """
        Auto-derive inventory status from current_stock vs reorder_level.
        Called on validate so the status is always consistent on save.
        """
        stock = float(self.current_stock or 0.0)
        reorder = float(self.reorder_level or 0.0)

        if stock <= 0:
            self.status = "Out of Stock"
        elif stock <= reorder:
            self.status = "Low Stock"
        else:
            self.status = "In Stock"

    def _update_valuation(self):
        """
        Calculates inventory valuations in compliance with Philippine Accounting Standard 2 (PAS 2):
            1. Cost Basis: Weighted Moving Average Cost (or Standard Cost)
            2. Net Realizable Value (PAS 2.6):
               NRV = Estimated Selling Price (Unit Price) - Estimated Costs necessary to make the Sale
            3. Lower of Cost and Net Realizable Value (PAS 2.9):
               LCNRV Unit Value = min(Cost, NRV)
            4. Impairment & Write-Down (PAS 2.34):
               If Cost > NRV, recognize write-down expense = (Cost - NRV) × Current Stock
            5. Balance Sheet Carrying Value:
               Carrying Amount = Current Stock × LCNRV Unit Value
        """
        stock = float(self.current_stock or 0.0)
        cost = float(
            self.moving_avg_cost
            if (self.moving_avg_cost is not None and float(self.moving_avg_cost) > 0)
            else (self.standard_cost or 0.0)
        )
        selling_price = float(self.unit_price or 0.0)
        selling_cost = float(self.estimated_selling_cost or 0.0)

        # Net Realizable Value (NRV)
        nrv = max(0.0, selling_price - selling_cost)
        self.nrv = round(nrv, 2)

        # Lower of Cost and Net Realizable Value (LCNRV)
        lcnrv = min(cost, nrv) if nrv > 0 else cost
        self.lcnrv_unit_value = round(lcnrv, 2)

        # Impairment flag and write-down loss
        if cost > nrv and nrv > 0 and stock > 0:
            self.is_impaired = 1
            self.write_down_amount = round((cost - nrv) * stock, 2)
        else:
            self.is_impaired = 0
            self.write_down_amount = 0.0

        # Total valuation at cost (historical / moving average)
        self.total_inventory_value = round(stock * cost, 2)

        # Total carrying amount on balance sheet (PAS 2 compliant)
        self.carrying_amount = round(stock * lcnrv, 2)

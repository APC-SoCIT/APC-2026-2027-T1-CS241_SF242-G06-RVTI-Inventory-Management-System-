# Copyright (c) 2026, RVTI Inventory Management System
import frappe
from frappe.model.document import Document


class RVTIWarehouse(Document):

    def validate(self):
        self._sync_transit_flag()

    def _sync_transit_flag(self):
        """
        Automatically set is_transit = 1 when warehouse_type is 'Transit'.
        This flag is later used by stock balance queries to exclude in-transit
        quantities from committed on-hand figures.
        """
        if self.warehouse_type == "Transit":
            self.is_transit = 1
        else:
            self.is_transit = 0

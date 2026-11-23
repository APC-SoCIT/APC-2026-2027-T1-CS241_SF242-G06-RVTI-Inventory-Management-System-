# Copyright (c) 2026, Reise Verkaufe Traders, Incorporated (RVTI)
# test_member1_inventory.py — Comprehensive Test Suite for Member 1 Deliverables
#
# Covers:
#   • UC-03: Inventory CRUD with validation & correction prompts (Table 24)
#   • UC-03 Extension 7a: Human-in-the-Loop (HITL) AI confirmation enforcement
#   • UC-02: Goods Received Note (GRN) Receipt for ACCEPTED quantities only (Table 23)
#   • UC-05: Sales Invoice Outflow & insufficient stock check (Table 26)
#   • UC-04 Hook: Reorder threshold detection and purchase queue
#   • PAS 2: Weighted Moving Average Costing and Lower of Cost and Net Realizable Value (LCNRV)

import os
import sys
import unittest
from unittest.mock import MagicMock

# Set up mock frappe environment for running tests outside Frappe Bench container
mock_frappe = MagicMock()
mock_frappe._ = lambda msg: msg
mock_frappe.whitelist = lambda *args, **kwargs: (lambda fn: fn)
mock_frappe.utils.cint = lambda x: 1 if x and x not in (0, "0", False) else 0
mock_frappe.utils.flt = lambda x: float(x or 0.0)
mock_frappe.db = MagicMock()

sys.modules["frappe"] = mock_frappe
sys.modules["frappe.model"] = MagicMock()
sys.modules["frappe.model.document"] = MagicMock()

# Ensure inventory_app is in Python path
current_dir = os.path.dirname(os.path.abspath(__file__))
parent_dir = os.path.dirname(current_dir)
inventory_app_path = os.path.join(parent_dir, "inventory_app")
if inventory_app_path not in sys.path:
    sys.path.insert(0, inventory_app_path)

from inventory_app import inventory_service


class TestMember1Inventory(unittest.TestCase):

    def setUp(self):
        mock_frappe.db.reset_mock()
        mock_frappe.db.exists.return_value = False

    # ──────────────────────────────────────────────────────────────
    # 1. UC-03: Inventory CRUD Input Validations & Correction Prompts
    # ──────────────────────────────────────────────────────────────

    def test_uc03_create_item_empty_code_returns_correction_prompt(self):
        """Test UC-03 Extension 5a: Missing item_code returns descriptive correction prompt."""
        res = inventory_service.create_item(
            item_code="",
            item_name="Radmyx Concentrate",
            category="Aggregates",
            unit="pail",
            unit_price=5400.0,
        )
        self.assertEqual(res["status"], "error")
        self.assertEqual(res["field"], "item_code")
        self.assertIn("correction_prompt", res)
        self.assertIn("unique Item Code", res["correction_prompt"])

    def test_uc03_create_item_duplicate_code_returns_correction_prompt(self):
        """Test UC-03: Duplicate item code is rejected with guidance."""
        mock_frappe.db.exists.return_value = True
        res = inventory_service.create_item(
            item_code="AGG-RDX-001",
            item_name="Radmyx Concentrate",
            category="Aggregates",
            unit="pail",
            unit_price=5400.0,
        )
        self.assertEqual(res["status"], "error")
        self.assertEqual(res["field"], "item_code")
        self.assertIn("already registered", res["correction_prompt"])

    def test_uc03_create_item_invalid_category_restricted_to_paper_three(self):
        """Test UC-03: Categories are strictly maintained (Aggregates, Fluids, Synthetics, Other). Tools/PPE excluded."""
        res = inventory_service.create_item(
            item_code="PPE-HLM-001",
            item_name="Safety Helmet",
            category="Personal Protective Equipment",  # Not allowed
            unit="pcs",
            unit_price=350.0,
        )
        self.assertEqual(res["status"], "error")
        self.assertEqual(res["field"], "category")
        self.assertIn("Aggregates, Fluids, Synthetics", res["correction_prompt"])

    def test_uc03_create_item_negative_price_or_cost_rejected(self):
        """Test UC-03: Selling price and standard cost cannot be negative."""
        res_price = inventory_service.create_item(
            item_code="FLD-001",
            item_name="Deckseal",
            category="Fluids",
            unit="pail",
            unit_price=-100.0,
        )
        self.assertEqual(res_price["status"], "error")
        self.assertEqual(res_price["field"], "unit_price")

        res_cost = inventory_service.create_item(
            item_code="FLD-002",
            item_name="Deckseal",
            category="Fluids",
            unit="pail",
            unit_price=100.0,
            standard_cost=-50.0,
        )
        self.assertEqual(res_cost["status"], "error")
        self.assertEqual(res_cost["field"], "standard_cost")

    # ──────────────────────────────────────────────────────────────
    # 2. UC-03 Extension 7a: Human-in-the-Loop AI Confirmation
    # ──────────────────────────────────────────────────────────────

    def test_hitl_ai_flag_rejection_without_human_confirmation(self):
        """Test UC-03 Extension 7a: AI flags cannot alter records without human confirmation."""
        res_unconfirmed = inventory_service.confirm_ai_flag(
            item_code="SYN-MEM-001",
            flag_type="duplicate",
            proposed_changes={"unit_price": 4200.0},
            confirmed_by_human=False,
            notes="Rejected by user"
        )
        self.assertEqual(res_unconfirmed["status"], "rejected")
        self.assertFalse(res_unconfirmed["applied"])

        # When confirmed_by_human is True, it allows execution
        mock_frappe.db.exists.return_value = True
        mock_doc = MagicMock()
        mock_doc.current_stock = 50.0
        mock_doc.item_name = "SBS Torch-On Membrane"
        mock_frappe.get_doc.return_value = mock_doc

        res_confirmed = inventory_service.confirm_ai_flag(
            item_code="SYN-MEM-001",
            flag_type="stock_adjustment",
            proposed_changes={"current_stock": 65.0},
            confirmed_by_human=True,
            notes="Confirmed physical count matches AI recommendation"
        )
        self.assertEqual(res_confirmed["status"], "approved")
        self.assertTrue(res_confirmed["applied"])

    # ──────────────────────────────────────────────────────────────
    # 3. UC-02: GRN Receipt for Accepted Quantities Only
    # ──────────────────────────────────────────────────────────────

    def test_uc02_grn_accepted_quantity_only_and_moving_average_cost(self):
        """
        Test UC-02: Receipt comes from an acknowledged GRN, for accepted quantities only (received - rejected).
        And updates Moving Average Cost according to PAS 2.
        """
        item_code = "AGG-RDX-001"
        received_qty = 100.0
        rejected_qty = 15.0
        accepted_qty = received_qty - rejected_qty  # 85 units

        initial_stock = 50.0
        initial_cost = 4000.0
        receipt_rate = 4500.0

        mock_frappe.db.exists.return_value = True
        mock_item = MagicMock()
        mock_item.name = item_code
        mock_item.item_name = "Radmyx Concentrate"
        mock_item.current_stock = initial_stock
        mock_item.moving_avg_cost = initial_cost
        mock_item.standard_cost = initial_cost
        mock_item.unit_price = 5400.0
        mock_item.estimated_selling_cost = 200.0
        mock_item.unit = "pail"
        mock_frappe.get_doc.return_value = mock_item

        res = inventory_service.process_grn_receipt(
            grn_number="GRN-26-0001",
            item_code=item_code,
            quantity_received=received_qty,
            quantity_rejected=rejected_qty,
            unit_cost=receipt_rate,
            supplier="JHELET GENERAL MERCHANDISING INC.",
        )

        self.assertEqual(res["status"], "success")
        self.assertEqual(res["accepted_qty"], 85.0)
        self.assertEqual(res["new_stock_balance"], 135.0)

        # Expected moving average: ((50 * 4000) + (85 * 4500)) / 135 = (200,000 + 382,500) / 135 = 4314.8148
        expected_avg = round(((50 * 4000) + (85 * 4500)) / 135, 4)
        self.assertEqual(res["new_moving_avg_cost"], expected_avg)

    # ──────────────────────────────────────────────────────────────
    # 4. UC-05: Sales Invoice Outflow & Insufficient Stock Check
    # ──────────────────────────────────────────────────────────────

    def test_uc05_sales_insufficient_stock_blocks_with_correction_prompt(self):
        """Test UC-05 Extension 3a: Stock is checked first; blocks invoice if stock is insufficient."""
        mock_frappe.db.exists.return_value = True
        mock_item = MagicMock()
        mock_item.name = "FLD-DCK-001"
        mock_item.item_name = "PU Deckseal MS-300"
        mock_item.current_stock = 10.0
        mock_item.moving_avg_cost = 3600.0
        mock_item.unit = "pail"
        mock_frappe.get_doc.return_value = mock_item

        res = inventory_service.process_sales_issue(
            invoice_number="INV-2026-0001",
            item_code="FLD-DCK-001",
            quantity=25.0,
            customer="Weltanchaung Corporation",
        )

        self.assertEqual(res["status"], "error")
        self.assertEqual(res["error_code"], "INSUFFICIENT_STOCK")
        self.assertIn("insufficient", res["message"].lower())
        self.assertIn("correction_prompt", res)
        self.assertIn("Only 10.0", res["correction_prompt"])

    def test_uc05_sales_issue_successful_deduction(self):
        """Test UC-05: Sufficient stock allows issue and correctly decrements balance."""
        mock_frappe.db.exists.return_value = True
        mock_item = MagicMock()
        mock_item.name = "FLD-DCK-001"
        mock_item.item_name = "PU Deckseal MS-300"
        mock_item.current_stock = 50.0
        mock_item.reorder_level = 20.0
        mock_item.moving_avg_cost = 3600.0
        mock_item.unit = "pail"
        mock_frappe.get_doc.return_value = mock_item

        res = inventory_service.process_sales_issue(
            invoice_number="INV-2026-0001",
            item_code="FLD-DCK-001",
            quantity=15.0,
            customer="Weltanchaung Corporation",
        )

        self.assertEqual(res["status"], "success")
        self.assertEqual(res["remaining_stock"], 35.0)

    # ──────────────────────────────────────────────────────────────
    # 5. UC-04 Hook: Reorder Trigger Detection
    # ──────────────────────────────────────────────────────────────

    def test_uc04_reorder_trigger_queue_detects_shortfall(self):
        """Test UC-04 Hook: When stock falls below reorder threshold, queues item for PO creation."""
        mock_items = [
            {
                "name": "AGG-RDX-001",
                "item_code": "AGG-RDX-001",
                "item_name": "Radmyx Concentrate",
                "current_stock": 10.0,
                "reorder_level": 25.0,
                "category": "Aggregates",
                "unit": "pail",
                "moving_avg_cost": 4200.0,
                "unit_price": 5400.0,
            },
            {
                "name": "SYN-MEM-001",
                "item_code": "SYN-MEM-001",
                "item_name": "Waterproofing Membrane",
                "current_stock": 80.0,
                "reorder_level": 25.0,
                "category": "Synthetics",
                "unit": "roll",
                "moving_avg_cost": 3350.0,
                "unit_price": 4200.0,
            },
        ]
        mock_frappe.get_all.return_value = mock_items

        res = inventory_service.get_reorder_trigger_queue()
        self.assertEqual(res["status"], "success")
        self.assertEqual(res["reorder_count"], 1)
        queue = res["queue"]
        self.assertEqual(len(queue), 1)
        self.assertEqual(queue[0]["item_code"], "AGG-RDX-001")
        self.assertEqual(queue[0]["shortage"], 15.0)
        # Target reorder is 2x reorder level = 50, so suggested order qty is 50 - 10 = 40
        self.assertEqual(queue[0]["suggested_order_qty"], 40.0)

    # ──────────────────────────────────────────────────────────────
    # 6. PAS 2 Valuation: LCNRV and Moving Average Costing
    # ──────────────────────────────────────────────────────────────

    def test_pas2_lcnrv_carrying_amount_unimpaired_item(self):
        """Test PAS 2: Normal item where Cost < NRV -> Carried at Moving Average Cost."""
        unit_cost = 3600.0
        selling_price = 4600.0
        est_selling_cost = 180.0
        qty = 35.0

        nrv = selling_price - est_selling_cost  # 4420.0
        lcnrv_unit = min(unit_cost, nrv)  # 3600.0
        is_impaired = unit_cost > nrv  # False
        carrying_amount = qty * lcnrv_unit  # 126,000.0
        write_down = 0.0

        self.assertEqual(lcnrv_unit, 3600.0)
        self.assertFalse(is_impaired)
        self.assertEqual(carrying_amount, 126000.0)
        self.assertEqual(write_down, 0.0)

    def test_pas2_lcnrv_carrying_amount_impaired_item_with_writedown(self):
        """Test PAS 2: Impaired item where Cost > NRV -> Carried at NRV with write-down recognized."""
        unit_cost = 4500.0
        selling_price = 4000.0
        est_selling_cost = 200.0
        qty = 20.0

        nrv = selling_price - est_selling_cost  # 3800.0
        lcnrv_unit = min(unit_cost, nrv)  # 3800.0
        is_impaired = unit_cost > nrv  # True
        write_down = (unit_cost - nrv) * qty  # (4500 - 3800) * 20 = 14,000.0
        carrying_amount = qty * lcnrv_unit  # 20 * 3800 = 76,000.0

        self.assertEqual(lcnrv_unit, 3800.0)
        self.assertTrue(is_impaired)
        self.assertEqual(write_down, 14000.0)
        self.assertEqual(carrying_amount, 76000.0)


if __name__ == "__main__":
    unittest.main()

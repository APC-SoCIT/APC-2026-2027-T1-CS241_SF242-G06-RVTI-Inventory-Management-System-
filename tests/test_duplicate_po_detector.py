"""
RVTI Duplicate PO Detector — Unit Test Suite
=============================================
Tests the duplicate purchase order detection logic.

Mapped to paper Use Cases:
  - US-04: AI duplicate PO detection
  - UC-04-TC03: System flags potential duplicate orders
"""

import sys
import os
import unittest
from datetime import datetime, timedelta

# =====================================================================
# 1. Mock Frappe Environment
# =====================================================================

class MockDB:
    def __init__(self):
        self.stock_entries = []
        self.stock_entry_items = {}  # parent -> [items]
        self.purchase_orders = []
        self.purchase_order_items = {}  # parent -> [items]

    def commit(self):
        pass


class MockFrappe:
    def __init__(self):
        self.db = MockDB()
        self.session = type("Session", (), {"user": "Administrator"})()
        self.PermissionError = Exception

    def throw(self, msg, exc=None):
        raise ValueError(msg)

    def get_all(self, doctype, filters=None, fields=None, pluck=None):
        if doctype == "RVTI Purchase Order":
            results = list(self.db.purchase_orders)
            if filters and "status" in filters:
                st = filters["status"]
                if isinstance(st, list) and st[0] == "in":
                    results = [r for r in results if r.get("status") in st[1]]
                else:
                    results = [r for r in results if r.get("status") == st]
            return results
        if doctype == "RVTI Purchase Order Item":
            parent = filters.get("parent") if filters else None
            return self.db.purchase_order_items.get(parent, [])
        if doctype == "RVTI Stock Entry":
            results = list(self.db.stock_entries)
            if filters:
                if "entry_type" in filters:
                    et = filters["entry_type"]
                    if isinstance(et, list) and et[0] == "in":
                        results = [r for r in results if r.get("entry_type") in et[1]]
                    else:
                        results = [r for r in results if r.get("entry_type") == et]
            return results
        if doctype == "RVTI Stock Entry Item":
            parent = filters.get("parent") if filters else None
            return self.db.stock_entry_items.get(parent, [])
        return []

    def _(self, msg, *a):
        return msg

    def whitelist(self, allow_guest=False):
        def decorator(f):
            return f
        return decorator


mock_frappe = MockFrappe()
# Attach utils as an attribute of mock_frappe AND as a separate module
utils_mod = type("utils", (), {
    "add_days": staticmethod(lambda date, days: "2026-11-02"),
    "today": staticmethod(lambda: "2026-11-16"),
})()
mock_frappe.utils = utils_mod
sys.modules["frappe"] = mock_frappe
sys.modules["frappe.model"] = type("mod", (), {})()
sys.modules["frappe.model.document"] = type("mod", (), {"Document": object})()
sys.modules["frappe.utils"] = utils_mod


sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "inventory_app")))
from inventory_app.ai.duplicate_po_detector import (
    check_duplicate_po,
    check_duplicate_po_for_recommendation,
)


# =====================================================================
# 2. Helper: Create a mock recommendation doc
# =====================================================================

class MockRecommendationItem:
    def __init__(self, item):
        self.item = item

class MockRecommendationDoc:
    def __init__(self, items):
        self.items = [MockRecommendationItem(i) for i in items]


# =====================================================================
# 3. Unit Tests
# =====================================================================

class TestDuplicatePODetector(unittest.TestCase):

    def setUp(self):
        mock_frappe.db.stock_entries = []
        mock_frappe.db.stock_entry_items = {}
        mock_frappe.db.purchase_orders = []
        mock_frappe.db.purchase_order_items = {}

    # ── Test 1: No recent entries → No duplicates ──
    def test_01_no_recent_entries(self):
        print("\n[TEST 1] No recent stock entries → no duplicates...")
        doc = MockRecommendationDoc(["ITEM-001", "ITEM-002"])
        result = check_duplicate_po_for_recommendation(doc)
        self.assertFalse(result["has_duplicates"])
        self.assertEqual(len(result["matches"]), 0)
        print("  -> No duplicates found ✓")

    # ── Test 2: Recent entry with overlapping items → Duplicate detected ──
    def test_02_duplicate_detected(self):
        print("\n[TEST 2] Recent entry with matching items → duplicate detected...")
        mock_frappe.db.stock_entries = [
            {
                "name": "SE-2026-0001",
                "entry_type": "Receipt",
                "posting_date": "2026-11-10",
                "supplier": "Supplier A",
                "status": "Submitted",
            }
        ]
        mock_frappe.db.stock_entry_items["SE-2026-0001"] = [
            {"item": "RVTI-CEMENT-001", "item_name": "Portland Cement", "qty": 100, "unit": "bags"},
            {"item": "RVTI-GRAVEL-001", "item_name": "Coarse Gravel", "qty": 10, "unit": "m³"},
        ]

        doc = MockRecommendationDoc(["RVTI-CEMENT-001", "RVTI-REBAR-001"])
        result = check_duplicate_po_for_recommendation(doc)

        self.assertTrue(result["has_duplicates"])
        self.assertEqual(len(result["matches"]), 1)
        self.assertEqual(result["matches"][0]["entry_name"], "SE-2026-0001")
        overlap = result["matches"][0]["overlapping_items"]
        self.assertEqual(len(overlap), 1)
        self.assertEqual(overlap[0]["item"], "RVTI-CEMENT-001")
        print(f"  -> Duplicate detected: Cement in SE-2026-0001 ✓")
        print(f"  -> Warning details populated: {len(result['details'])} chars ✓")

    # ── Test 3: Recent entry with NO overlapping items → No duplicate ──
    def test_03_no_overlap(self):
        print("\n[TEST 3] Recent entry with different items → no duplicate...")
        mock_frappe.db.stock_entries = [
            {
                "name": "SE-2026-0002",
                "entry_type": "Receipt",
                "posting_date": "2026-11-12",
                "supplier": "Supplier B",
                "status": "Submitted",
            }
        ]
        mock_frappe.db.stock_entry_items["SE-2026-0002"] = [
            {"item": "RVTI-PAINT-001", "item_name": "Latex Paint", "qty": 20, "unit": "L"},
        ]

        doc = MockRecommendationDoc(["RVTI-CEMENT-001", "RVTI-GRAVEL-001"])
        result = check_duplicate_po_for_recommendation(doc)

        self.assertFalse(result["has_duplicates"])
        print("  -> No overlap with recent entries ✓")

    # ── Test 4: Multiple overlapping entries ──
    def test_04_multiple_overlaps(self):
        print("\n[TEST 4] Multiple recent entries with overlapping items...")
        mock_frappe.db.stock_entries = [
            {"name": "SE-A", "entry_type": "Receipt", "posting_date": "2026-11-10", "supplier": "Sup A", "status": "Submitted"},
            {"name": "SE-B", "entry_type": "Receipt", "posting_date": "2026-11-12", "supplier": "Sup B", "status": "Submitted"},
        ]
        mock_frappe.db.stock_entry_items["SE-A"] = [
            {"item": "RVTI-CEMENT-001", "item_name": "Cement", "qty": 50, "unit": "bags"},
        ]
        mock_frappe.db.stock_entry_items["SE-B"] = [
            {"item": "RVTI-CEMENT-001", "item_name": "Cement", "qty": 30, "unit": "bags"},
            {"item": "RVTI-GRAVEL-001", "item_name": "Gravel", "qty": 5, "unit": "m³"},
        ]

        doc = MockRecommendationDoc(["RVTI-CEMENT-001", "RVTI-GRAVEL-001"])
        result = check_duplicate_po_for_recommendation(doc)

        self.assertTrue(result["has_duplicates"])
        self.assertEqual(len(result["matches"]), 2)
        print(f"  -> 2 duplicate entries detected ✓")

    # ── Test 5: Only 'Receipt' entries are checked (not Dispatch) ──
    def test_05_only_receipts_checked(self):
        print("\n[TEST 5] Only Receipt entries should be checked, not Dispatch...")
        mock_frappe.db.stock_entries = [
            {"name": "SE-DISPATCH", "entry_type": "Dispatch", "posting_date": "2026-11-14", "supplier": "", "status": "Submitted"},
        ]
        mock_frappe.db.stock_entry_items["SE-DISPATCH"] = [
            {"item": "RVTI-CEMENT-001", "item_name": "Cement", "qty": 100, "unit": "bags"},
        ]

        doc = MockRecommendationDoc(["RVTI-CEMENT-001"])
        result = check_duplicate_po_for_recommendation(doc)

        # Dispatch entries should be filtered out by the entry_type filter
        self.assertFalse(result["has_duplicates"])
        print("  -> Dispatch entries correctly ignored ✓")

    # ── Test 6: Empty recommendation → No duplicates ──
    def test_06_empty_recommendation(self):
        print("\n[TEST 6] Empty recommendation (no items) → no duplicates...")
        doc = MockRecommendationDoc([])
        result = check_duplicate_po_for_recommendation(doc)
        self.assertFalse(result["has_duplicates"])
        print("  -> Empty recommendation handled ✓")

    # ── Test 7: Warning details contain useful information ──
    def test_07_warning_details_content(self):
        print("\n[TEST 7] Warning details should contain actionable information...")
        mock_frappe.db.stock_entries = [
            {"name": "SE-WARN", "entry_type": "Receipt", "posting_date": "2026-11-15", "supplier": "Hardware Plus", "status": "Submitted"},
        ]
        mock_frappe.db.stock_entry_items["SE-WARN"] = [
            {"item": "RVTI-CEMENT-001", "item_name": "Portland Cement", "qty": 200, "unit": "bags"},
        ]

        doc = MockRecommendationDoc(["RVTI-CEMENT-001"])
        result = check_duplicate_po_for_recommendation(doc)

        self.assertIn("DUPLICATE ORDER WARNING", result["details"])
        self.assertIn("SE-WARN", result["details"])
        self.assertIn("Hardware Plus", result["details"])
        self.assertIn("Portland Cement", result["details"])
        self.assertIn("verify", result["details"].lower())
        print("  -> Warning text contains entry name, supplier, item name, and actionable advice ✓")

    # ── Test 8: Open RVTI Purchase Orders trigger duplicate PO warning ──
    def test_08_open_purchase_order_detected(self):
        mock_frappe.db.purchase_orders = [
            {
                "name": "RVTI-PO-2026-0009",
                "order_date": "2026-11-15",
                "supplier": "JHELET GENERAL MERCHANDISING INC.",
                "status": "Pending Approval",
            }
        ]
        mock_frappe.db.purchase_order_items["RVTI-PO-2026-0009"] = [
            {"item": "SYN-RAD-001", "item_name": "RADMYX - INTEGRAL WATERPROOFING", "qty": 100, "unit": "kg"},
        ]

        res_rec = check_duplicate_po_for_recommendation(MockRecommendationDoc(["SYN-RAD-001"]))
        self.assertTrue(res_rec["has_duplicates"])
        self.assertEqual(res_rec["matches"][0]["source_doctype"], "RVTI Purchase Order")
        self.assertEqual(res_rec["matches"][0]["entry_name"], "RVTI-PO-2026-0009")

        res_api = check_duplicate_po('["SYN-RAD-001"]')
        self.assertTrue(res_api["has_duplicates"])
        self.assertIn("RVTI-PO-2026-0009", res_api["details"])

    # ── Test 9: Material Receipt stock entries also trigger duplicate check ──
    def test_09_material_receipt_entry_detected(self):
        mock_frappe.db.stock_entries = [
            {"name": "RVTI-SE-2026-0012", "entry_type": "Material Receipt", "posting_date": "2026-11-14", "supplier": "EEI", "status": "Submitted"},
        ]
        mock_frappe.db.stock_entry_items["RVTI-SE-2026-0012"] = [
            {"item": "AGG-CMN-001", "item_name": "Portland Cement", "qty": 50, "unit": "bags"},
        ]
        res = check_duplicate_po(["AGG-CMN-001"])
        self.assertTrue(res["has_duplicates"])
        self.assertEqual(res["matches"][0]["entry_name"], "RVTI-SE-2026-0012")

    # ── Test 10: Draft/Cancelled Stock Entries ignored and RBAC enforced ──
    def test_10_draft_and_cancelled_entries_ignored_and_rbac(self):
        mock_frappe.db.stock_entries = [
            {"name": "SE-DRAFT", "entry_type": "Material Receipt", "posting_date": "2026-11-14", "supplier": "EEI", "status": "Draft"},
            {"name": "SE-CANCEL", "entry_type": "Material Receipt", "posting_date": "2026-11-14", "supplier": "EEI", "status": "Cancelled"},
        ]
        mock_frappe.db.stock_entry_items["SE-DRAFT"] = [{"item": "AGG-CMN-001", "item_name": "Cement", "qty": 10, "unit": "bags"}]
        mock_frappe.db.stock_entry_items["SE-CANCEL"] = [{"item": "AGG-CMN-001", "item_name": "Cement", "qty": 10, "unit": "bags"}]

        res = check_duplicate_po(["AGG-CMN-001"])
        self.assertFalse(res["has_duplicates"])

        mock_frappe.get_roles = lambda u=None: ["RVTI Sales"]
        orig_user = mock_frappe.session.user
        try:
            mock_frappe.session.user = "sales@rvti.com"
            with self.assertRaises(ValueError):
                check_duplicate_po(["AGG-CMN-001"])
        finally:
            mock_frappe.session.user = orig_user
            if hasattr(mock_frappe, "get_roles"):
                delattr(mock_frappe, "get_roles")


if __name__ == "__main__":
    print("=" * 65)
    print("      RVTI DUPLICATE PO DETECTOR: UNIT TEST SUITE")
    print("=" * 65)
    unittest.main(verbosity=2)

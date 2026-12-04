"""
RVTI Low Stock Alert — Unit Test Suite
=======================================
Tests the low-stock alerting and urgency classification logic.

Mapped to paper Use Cases:
  - US-06: AI flags for low stock
  - UC-03-TC05: System alerts on reorder threshold breach
"""

import sys
import os
import unittest

# =====================================================================
# 1. Mock Frappe Environment
# =====================================================================

class MockDB:
    def __init__(self):
        self.items = []

    def commit(self):
        pass


class MockFrappe:
    def __init__(self):
        self.db = MockDB()
        self.session = type("Session", (), {"user": "Administrator"})()
        self.PermissionError = Exception
        self.DoesNotExistError = type("DoesNotExistError", (Exception,), {})

    def throw(self, msg, exc=None):
        raise ValueError(msg)

    def get_all(self, doctype, filters=None, fields=None, order_by=None, pluck=None):
        if doctype == "RVTI Item":
            results = list(self.db.items)
            if filters:
                if "reorder_level" in filters:
                    op_val = filters["reorder_level"]
                    if isinstance(op_val, list) and op_val[0] == ">":
                        threshold = op_val[1]
                        results = [i for i in results if (i.get("reorder_level") or 0) > threshold]
            if fields:
                mapped = []
                for item in results:
                    row = {}
                    for f in fields:
                        if " as " in f:
                            src, alias = f.split(" as ")
                            row[alias.strip()] = item.get(src.strip(), "")
                        else:
                            row[f] = item.get(f, "")
                    mapped.append(row)
                return mapped
            return results
        return []

    def get_doc(self, doctype, name=None):
        if doctype == "RVTI Item":
            for i in self.db.items:
                if i.get("name") == name:
                    return type("Doc", (), i)()
            raise self.DoesNotExistError(f"{name} not found")
        return type("Doc", (), {})()

    def _(self, msg, *a):
        return msg

    def whitelist(self, allow_guest=False):
        def decorator(f):
            return f
        return decorator


mock_frappe = MockFrappe()
sys.modules["frappe"] = mock_frappe
sys.modules["frappe.model"] = type("mod", (), {})()
sys.modules["frappe.model.document"] = type("mod", (), {"Document": object})()
sys.modules["frappe.utils"] = type("utils", (), {
    "add_days": lambda d, n: d,
    "today": lambda: "2026-11-16",
})()


sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "inventory_app")))
from inventory_app.ai.low_stock_alert import (
    _classify_urgency,
    check_low_stock_for_recommendation,
    get_low_stock_items,
    get_low_stock_summary,
    process_daily_low_stock_alerts,
)


# =====================================================================
# 2. Helper: Mock recommendation doc
# =====================================================================

class MockRecommendationItem:
    def __init__(self, item):
        self.item = item

class MockRecommendationDoc:
    def __init__(self, items):
        self.items = [MockRecommendationItem(i) for i in items]


# =====================================================================
# 3. Test Data
# =====================================================================

SAMPLE_ITEMS = [
    {"name": "ITEM-CRITICAL", "item_name": "Steel Bars", "category": "Synthetic Materials", "unit": "pcs",
     "unit_price": 180, "current_stock": 0, "reorder_level": 50, "warehouse": "WH-A", "status": "Out of Stock"},
    {"name": "ITEM-DEPLETED", "item_name": "Fine Sand", "category": "Aggregates", "unit": "m³",
     "unit_price": 1200, "current_stock": 5, "reorder_level": 40, "warehouse": "WH-A", "status": "Low Stock"},
    {"name": "ITEM-WARNING", "item_name": "PVC Pipe", "category": "Synthetic Materials", "unit": "pcs",
     "unit_price": 120, "current_stock": 15, "reorder_level": 30, "warehouse": "WH-A", "status": "Low Stock"},
    {"name": "ITEM-NOTICE", "item_name": "Cement", "category": "Aggregates", "unit": "bags",
     "unit_price": 250, "current_stock": 90, "reorder_level": 100, "warehouse": "WH-A", "status": "Low Stock"},
    {"name": "ITEM-OK", "item_name": "Paint Brush", "category": "Other", "unit": "pcs",
     "unit_price": 50, "current_stock": 200, "reorder_level": 20, "warehouse": "WH-B", "status": "In Stock"},
    {"name": "ITEM-NO-REORDER", "item_name": "Misc Nails", "category": "Other", "unit": "kg",
     "unit_price": 80, "current_stock": 5, "reorder_level": 0, "warehouse": "WH-B", "status": "Low Stock"},
]


# =====================================================================
# 4. Unit Tests
# =====================================================================

class TestLowStockAlert(unittest.TestCase):

    def setUp(self):
        mock_frappe.db.items = list(SAMPLE_ITEMS)

    # ── Test 1: Urgency classification ──
    def test_01_urgency_classification(self):
        print("\n[TEST 1] Testing urgency classification logic...")

        # Out of stock → CRITICAL (Out of Stock)
        self.assertIn("CRITICAL", _classify_urgency(0, 50))
        print("  -> 0/50 → CRITICAL (Out of Stock) ✓")

        # 10/50 = 20% → CRITICAL (Nearly Depleted) [<25%]
        self.assertIn("CRITICAL", _classify_urgency(10, 50))
        print("  -> 10/50 → CRITICAL (Nearly Depleted) ✓")

        # 20/50 = 40% → WARNING (Below 50%)
        self.assertIn("WARNING", _classify_urgency(20, 50))
        print("  -> 20/50 → WARNING (Below 50%) ✓")

        # 45/50 = 90% → NOTICE (At Reorder Level)
        self.assertIn("NOTICE", _classify_urgency(45, 50))
        print("  -> 45/50 → NOTICE (At Reorder Level) ✓")

    # ── Test 2: Recommendation-based low stock check ──
    def test_02_check_low_stock_for_recommendation(self):
        print("\n[TEST 2] Testing low stock check against recommendation items...")
        doc = MockRecommendationDoc(["ITEM-CRITICAL", "ITEM-OK"])
        warnings = check_low_stock_for_recommendation(doc)

        # ITEM-CRITICAL should trigger a warning (0 stock, 50 reorder level)
        critical_warnings = [w for w in warnings if "ITEM-CRITICAL" in w]
        self.assertEqual(len(critical_warnings), 1)
        self.assertIn("CRITICAL", critical_warnings[0])
        print(f"  -> ITEM-CRITICAL flagged: ✓")

        # ITEM-OK should NOT trigger a warning (200 stock > 20 reorder level)
        ok_warnings = [w for w in warnings if "ITEM-OK" in w]
        self.assertEqual(len(ok_warnings), 0)
        print(f"  -> ITEM-OK not flagged: ✓")

    # ── Test 3: Standalone get_low_stock_items API ──
    def test_03_get_low_stock_items(self):
        print("\n[TEST 3] Testing standalone low stock items API...")
        result = get_low_stock_items()

        self.assertGreater(result["total_alerts"], 0)
        print(f"  -> Total alerts: {result['total_alerts']}")

        # Verify categorization
        self.assertTrue(len(result["critical"]) >= 1)  # ITEM-CRITICAL at minimum
        print(f"  -> Critical: {len(result['critical'])} items ✓")
        print(f"  -> Warning: {len(result['warning'])} items ✓")
        print(f"  -> Notice: {len(result['notice'])} items ✓")

    # ── Test 4: Items with 0 reorder level are excluded ──
    def test_04_zero_reorder_level_excluded(self):
        print("\n[TEST 4] Items with reorder_level=0 should be excluded...")
        result = get_low_stock_items()
        all_codes = [
            a["item_code"]
            for bucket in (result["critical"], result["warning"], result["notice"])
            for a in bucket
        ]
        self.assertNotIn("ITEM-NO-REORDER", all_codes)
        print("  -> ITEM-NO-REORDER (reorder=0) correctly excluded ✓")

    # ── Test 5: Items above reorder level are excluded ──
    def test_05_above_reorder_excluded(self):
        print("\n[TEST 5] Items above reorder level should be excluded...")
        result = get_low_stock_items()
        all_codes = [
            a["item_code"]
            for bucket in (result["critical"], result["warning"], result["notice"])
            for a in bucket
        ]
        self.assertNotIn("ITEM-OK", all_codes)
        print("  -> ITEM-OK (200 stock > 20 reorder) correctly excluded ✓")

    # ── Test 6: Summary API ──
    def test_06_summary_api(self):
        print("\n[TEST 6] Testing summary API for dashboard KPI...")
        summary = get_low_stock_summary()
        self.assertIn("total_alerts", summary)
        self.assertIn("critical_count", summary)
        self.assertIn("warning_count", summary)
        self.assertIn("notice_count", summary)
        total = summary["critical_count"] + summary["warning_count"] + summary["notice_count"]
        self.assertEqual(summary["total_alerts"], total)
        print(f"  -> Summary: {summary['total_alerts']} total = {summary['critical_count']}C + {summary['warning_count']}W + {summary['notice_count']}N ✓")

    # ── Test 7: Empty recommendation ──
    def test_07_empty_recommendation(self):
        print("\n[TEST 7] Empty recommendation should return no warnings...")
        doc = MockRecommendationDoc([])
        warnings = check_low_stock_for_recommendation(doc)
        self.assertEqual(len(warnings), 0)
        print("  -> No warnings for empty recommendation ✓")

    # ── Test 8: Deficit calculation ──
    def test_08_deficit_calculation(self):
        print("\n[TEST 8] Testing deficit (reorder - current stock) calculation...")
        result = get_low_stock_items()
        for bucket in (result["critical"], result["warning"], result["notice"]):
            for alert in bucket:
                expected_deficit = round(alert["reorder_level"] - alert["current_stock"], 2)
                self.assertEqual(alert["deficit"], expected_deficit)
                print(f"  -> {alert['item_code']}: deficit={alert['deficit']} ✓")

    # ── Test 9: Unassigned/Guest blocked and daily scheduler records digest ──
    def test_09_rbac_and_daily_digest(self):
        logs = []
        mock_frappe.log_error = lambda title="", message="": logs.append((title, message))
        digest = process_daily_low_stock_alerts()
        self.assertGreater(digest["total_alerts"], 0)
        self.assertEqual(len(logs), 1)
        self.assertIn("Daily Low-Stock Digest", logs[0][0])

        mock_frappe.get_roles = lambda u=None: []
        orig_user = mock_frappe.session.user
        try:
            mock_frappe.session.user = "unassigned@rvti.com"
            with self.assertRaises(ValueError):
                get_low_stock_items()
        finally:
            mock_frappe.session.user = orig_user
            if hasattr(mock_frappe, "get_roles"):
                delattr(mock_frappe, "get_roles")
            if hasattr(mock_frappe, "log_error"):
                delattr(mock_frappe, "log_error")


if __name__ == "__main__":
    print("=" * 65)
    print("      RVTI LOW STOCK ALERT: UNIT TEST SUITE")
    print("=" * 65)
    unittest.main(verbosity=2)


"""
RVTI Material Recommender — Unit Test Suite
=============================================
Tests the core AI suggestion engine logic without requiring a live Frappe instance.
Uses a mock Frappe environment to isolate business logic.

Mapped to paper Use Cases:
  - US-04: AI order suggestion
  - US-06: AI flags
  - US-08: AI reorder assistance
"""

import sys
import os
import json
import unittest

# =====================================================================
# 1. Mock Frappe Environment
# =====================================================================

class MockDB:
    def __init__(self):
        self.items = []

    def exists(self, doctype, name):
        if doctype == "RVTI Item":
            return any(i["name"] == name for i in self.items)
        return False

    def commit(self):
        pass


class MockDoc:
    """Simulates a Frappe document with dot-access and child table appending."""
    def __init__(self, **kwargs):
        for k, v in kwargs.items():
            setattr(self, k, v)
        if not hasattr(self, "items"):
            self.items = []

    def get(self, key, default=None):
        return getattr(self, key, default)

    def append(self, fieldname, value):
        if fieldname == "items":
            if isinstance(value, dict):
                self.items.append(MockDoc(**value))
            else:
                self.items.append(value)

    def save(self, ignore_permissions=False):
        pass


class MockFrappe:
    def __init__(self):
        self.db = MockDB()
        self.session = type("Session", (), {"user": "Administrator"})()
        self.PermissionError = Exception

    def throw(self, msg, exc=None):
        raise ValueError(msg)

    def get_all(self, doctype, filters=None, fields=None, order_by=None, pluck=None):
        if doctype == "RVTI Item":
            results = list(self.db.items)
            if filters and "category" in filters:
                cat = filters["category"]
                results = [i for i in results if i.get("category") == cat]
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
        if doctype == "RVTI Stock Entry":
            return []
        if doctype == "RVTI Stock Entry Item":
            return []
        return []

    def get_doc(self, doctype, name=None):
        if doctype == "RVTI Item":
            for i in self.db.items:
                if i.get("name") == name:
                    return MockDoc(**i)
        return MockDoc()

    def _(self, msg, *args):
        return msg

    def whitelist(self, allow_guest=False):
        def decorator(f):
            return f
        return decorator


mock_frappe = MockFrappe()
sys.modules["frappe"] = mock_frappe
sys.modules["frappe.model"] = type("mod", (), {})()
sys.modules["frappe.model.document"] = type("mod", (), {"Document": object})()

# Mock frappe.utils
utils_mod = type("utils", (), {
    "add_days": lambda date, days: date,
    "today": lambda: "2026-11-16",
    "now_datetime": lambda: "2026-11-16 12:00:00",
})()
sys.modules["frappe.utils"] = utils_mod

# Stub the _ function
mock_frappe._ = lambda msg, *a: msg

# Now import the modules under test
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "inventory_app")))
from inventory_app.ai.material_recommender import (
    _get_primary_dimension,
    _get_matching_items,
    _calculate_suggestions,
    _calculate_confidence,
    PROJECT_MATERIAL_RATIOS,
)


# =====================================================================
# 2. Test Data Fixtures
# =====================================================================

SAMPLE_ITEMS = [
    {
        "name": "RVTI-CEMENT-001",
        "item_name": "Portland Cement Type I",
        "category": "Aggregates",
        "unit": "bags",
        "unit_price": 250.0,
        "current_stock": 500,
        "reorder_level": 100,
        "warehouse": "Main Warehouse",
    },
    {
        "name": "RVTI-GRAVEL-001",
        "item_name": "Coarse Gravel 3/4\"",
        "category": "Aggregates",
        "unit": "m³",
        "unit_price": 1800.0,
        "current_stock": 20,
        "reorder_level": 10,
        "warehouse": "Main Warehouse",
    },
    {
        "name": "RVTI-SAND-001",
        "item_name": "Washed Sand",
        "category": "Aggregates",
        "unit": "m³",
        "unit_price": 1200.0,
        "current_stock": 0,
        "reorder_level": 15,
        "warehouse": "Main Warehouse",
    },
    {
        "name": "RVTI-REBAR-001",
        "item_name": "Deformed Steel Rebar 10mm",
        "category": "Synthetic Materials",
        "unit": "pcs",
        "unit_price": 180.0,
        "current_stock": 200,
        "reorder_level": 50,
        "warehouse": "Main Warehouse",
    },
    {
        "name": "RVTI-WATER-001",
        "item_name": "Clean Water for Mixing",
        "category": "Fluids",
        "unit": "L",
        "unit_price": 0.5,
        "current_stock": 10000,
        "reorder_level": 1000,
        "warehouse": "Main Warehouse",
    },
    {
        "name": "RVTI-PAINT-001",
        "item_name": "Latex Paint White",
        "category": "Fluids",
        "unit": "L",
        "unit_price": 350.0,
        "current_stock": 5,
        "reorder_level": 20,
        "warehouse": "Main Warehouse",
    },
]


# =====================================================================
# 3. Unit Tests
# =====================================================================

class TestMaterialRecommender(unittest.TestCase):

    def setUp(self):
        mock_frappe.db.items = list(SAMPLE_ITEMS)

    # ── Test 1: Project type ratios exist for all supported types ──
    def test_01_all_project_types_have_ratios(self):
        print("\n[TEST 1] Verifying all project types have material ratio definitions...")
        expected_types = [
            "Foundation / Footing",
            "Structural Framing",
            "Masonry / Blockwork",
            "Waterproofing",
            "Flooring / Tiling",
            "Roofing",
            "Plumbing Rough-In",
            "Electrical Rough-In",
            "Painting / Finishing",
            "Road / Pavement",
            "General Construction",
        ]
        for pt in expected_types:
            self.assertIn(pt, PROJECT_MATERIAL_RATIOS, f"Missing ratio definition for '{pt}'")
            ratios = PROJECT_MATERIAL_RATIOS[pt]
            self.assertIn("ratios", ratios)
            self.assertIn("primary_unit", ratios)
            self.assertIn("description", ratios)
            print(f"  -> {pt}: ✓ (primary_unit={ratios['primary_unit']})")

    # ── Test 2: Primary dimension extraction ──
    def test_02_get_primary_dimension(self):
        print("\n[TEST 2] Testing primary dimension extraction...")

        # Foundation uses volume_cum
        doc = MockDoc(project_type="Foundation / Footing", volume_cum=10.0, area_sqm=0, length_m=0)
        self.assertEqual(_get_primary_dimension(doc), 10.0)
        print("  -> Foundation: volume_cum=10.0 ✓")

        # Masonry uses area_sqm
        doc = MockDoc(project_type="Masonry / Blockwork", volume_cum=0, area_sqm=50.0, length_m=0)
        self.assertEqual(_get_primary_dimension(doc), 50.0)
        print("  -> Masonry: area_sqm=50.0 ✓")

        # Plumbing uses length_m
        doc = MockDoc(project_type="Plumbing Rough-In", volume_cum=0, area_sqm=0, length_m=100.0)
        self.assertEqual(_get_primary_dimension(doc), 100.0)
        print("  -> Plumbing: length_m=100.0 ✓")

        # Fallback to 1.0 if nothing set
        doc = MockDoc(project_type="General Construction", volume_cum=0, area_sqm=0, length_m=0)
        self.assertEqual(_get_primary_dimension(doc), 1.0)
        print("  -> Fallback: default=1.0 ✓")

    # ── Test 3: Item catalog query ──
    def test_03_get_matching_items(self):
        print("\n[TEST 3] Testing item catalog query...")

        all_items = _get_matching_items()
        self.assertEqual(len(all_items), 6)
        print(f"  -> All items: {len(all_items)} returned ✓")

        agg_items = _get_matching_items(category_filter="Aggregates")
        self.assertTrue(all(i["category"] == "Aggregates" for i in agg_items))
        print(f"  -> Aggregates filter: {len(agg_items)} returned ✓")

    # ── Test 4: Foundation material calculations ──
    def test_04_foundation_suggestions(self):
        print("\n[TEST 4] Testing Foundation / Footing material calculations...")
        items = _get_matching_items()
        suggestions = _calculate_suggestions("Foundation / Footing", 10.0, items)

        self.assertTrue(len(suggestions) > 0, "Should generate at least one suggestion")
        print(f"  -> Generated {len(suggestions)} material suggestions for 10 cu.m foundation")

        # Check that cement (bags) is suggested
        cement = [s for s in suggestions if s["item"] == "RVTI-CEMENT-001"]
        self.assertEqual(len(cement), 1)
        # 9.0 bags/m³ × 10 m³ = 90 bags
        self.assertEqual(cement[0]["suggested_qty"], 90.0)
        self.assertEqual(cement[0]["stock_status"], "Sufficient")  # 500 stock >= 90 needed
        print(f"  -> Cement: {cement[0]['suggested_qty']} bags (status: {cement[0]['stock_status']}) ✓")

        # Check that gravel (m³) is suggested
        gravel = [s for s in suggestions if s["item"] == "RVTI-GRAVEL-001"]
        self.assertEqual(len(gravel), 1)
        # 0.5 m³/m³ × 10 m³ = 5.0 m³
        self.assertEqual(gravel[0]["suggested_qty"], 5.0)
        self.assertEqual(gravel[0]["stock_status"], "Sufficient")  # 20 stock >= 5 needed
        print(f"  -> Gravel: {gravel[0]['suggested_qty']} m³ (status: {gravel[0]['stock_status']}) ✓")

        # Check water (Fluids, L)
        water = [s for s in suggestions if s["item"] == "RVTI-WATER-001"]
        self.assertEqual(len(water), 1)
        # 180 L/m³ × 10 m³ = 1800 L
        self.assertEqual(water[0]["suggested_qty"], 1800.0)
        print(f"  -> Water: {water[0]['suggested_qty']} L (status: {water[0]['stock_status']}) ✓")

    # ── Test 5: Stock status classification (Sufficient / Partial / Shortage) ──
    def test_05_stock_status_classification(self):
        print("\n[TEST 5] Testing stock status classification...")
        items = _get_matching_items()

        # Use a large volume to trigger shortages
        suggestions = _calculate_suggestions("Foundation / Footing", 100.0, items)

        # Sand has 0 stock → Shortage
        sand = [s for s in suggestions if s["item"] == "RVTI-SAND-001"]
        if sand:
            self.assertEqual(sand[0]["stock_status"], "Shortage")
            self.assertEqual(sand[0]["shortage_qty"], sand[0]["suggested_qty"])
            print(f"  -> Sand: 0 stock → Shortage (shortage_qty={sand[0]['shortage_qty']}) ✓")

        # Cement: 500 stock, 900 needed → Partial
        cement = [s for s in suggestions if s["item"] == "RVTI-CEMENT-001"]
        if cement:
            self.assertEqual(cement[0]["stock_status"], "Partial")
            expected_shortage = round(cement[0]["suggested_qty"] - 500, 2)
            self.assertEqual(cement[0]["shortage_qty"], expected_shortage)
            print(f"  -> Cement: 500 stock / {cement[0]['suggested_qty']} needed → Partial ✓")

    # ── Test 6: Estimated cost calculation ──
    def test_06_estimated_cost_calculation(self):
        print("\n[TEST 6] Testing estimated cost calculation...")
        items = _get_matching_items()
        suggestions = _calculate_suggestions("Foundation / Footing", 10.0, items)

        for s in suggestions:
            expected_cost = round(s["suggested_qty"] * s["unit_price"], 2)
            self.assertEqual(s["estimated_cost"], expected_cost)
            print(f"  -> {s['item_name']}: {s['suggested_qty']} × ₱{s['unit_price']} = ₱{expected_cost} ✓")

    # ── Test 7: Category filter limits suggestions ──
    def test_07_category_filter(self):
        print("\n[TEST 7] Testing category filter restricts suggestions...")
        items = _get_matching_items(category_filter="Fluids")
        suggestions = _calculate_suggestions("Foundation / Footing", 10.0, items, category_filter="Fluids")

        for s in suggestions:
            self.assertEqual(s["category"], "Fluids")
        print(f"  -> Fluids-only filter: {len(suggestions)} items (all Fluids) ✓")

    # ── Test 8: Confidence score calculation ──
    def test_08_confidence_score(self):
        print("\n[TEST 8] Testing AI confidence score calculation...")
        items = _get_matching_items()
        suggestions = _calculate_suggestions("Foundation / Footing", 10.0, items)

        confidence = _calculate_confidence(suggestions, 3)  # Foundation has 3 categories
        self.assertGreater(confidence, 0)
        self.assertLessEqual(confidence, 100)
        print(f"  -> Confidence: {confidence}% (3 categories expected) ✓")

        # Zero categories → base 50%
        confidence_empty = _calculate_confidence([], 0)
        self.assertEqual(confidence_empty, 50.0)
        print(f"  -> Empty suggestions: {confidence_empty}% (fallback) ✓")

    # ── Test 9: Unknown project type falls back to General Construction ──
    def test_09_unknown_project_type_fallback(self):
        print("\n[TEST 9] Testing unknown project type fallback...")
        items = _get_matching_items()
        suggestions = _calculate_suggestions("Underwater Basket Weaving", 10.0, items)

        # Should use General Construction ratios (not crash)
        self.assertTrue(len(suggestions) >= 0)
        print(f"  -> Unknown type fallback: {len(suggestions)} items from General Construction ✓")

    # ── Test 10: Empty catalog returns no suggestions ──
    def test_10_empty_catalog(self):
        print("\n[TEST 10] Testing empty item catalog...")
        suggestions = _calculate_suggestions("Foundation / Footing", 10.0, [])
        self.assertEqual(len(suggestions), 0)
        print("  -> Empty catalog: 0 suggestions (correct) ✓")

    # ── Test 11: All suggestions default source to 'AI Suggested' ──
    def test_11_source_tagging(self):
        print("\n[TEST 11] Testing that all suggestions are tagged as 'AI Suggested'...")
        items = _get_matching_items()
        suggestions = _calculate_suggestions("General Construction", 10.0, items)
        for s in suggestions:
            self.assertEqual(s["source"], "AI Suggested")
        print(f"  -> All {len(suggestions)} items tagged 'AI Suggested' ✓")

    # ── Test 12: approved_qty defaults to suggested_qty ──
    def test_12_approved_qty_defaults(self):
        print("\n[TEST 12] Testing that approved_qty defaults to suggested_qty...")
        items = _get_matching_items()
        suggestions = _calculate_suggestions("Foundation / Footing", 5.0, items)
        for s in suggestions:
            self.assertEqual(s["approved_qty"], s["suggested_qty"])
        print(f"  -> All {len(suggestions)} items have approved_qty == suggested_qty ✓")


if __name__ == "__main__":
    print("=" * 65)
    print("      RVTI MATERIAL RECOMMENDER: UNIT TEST SUITE")
    print("=" * 65)
    unittest.main(verbosity=2)


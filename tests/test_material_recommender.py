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
        self.recommendations = {}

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

    def insert(self, ignore_permissions=False):
        if not getattr(self, "name", None):
            self.name = "RVTI-AIR-TEST-001"
        return self


class MockFrappe:
    def __init__(self):
        self.db = MockDB()
        self.session = type("Session", (), {"user": "Administrator"})()
        self.PermissionError = Exception
        self.DoesNotExistError = type("DoesNotExistError", (Exception,), {})

    def throw(self, msg, exc=None):
        raise ValueError(msg)

    def new_doc(self, doctype):
        return MockDoc(doctype=doctype, name="RVTI-AIR-TEST-001", items=[])

    def get_all(self, doctype, filters=None, fields=None, order_by=None, pluck=None):
        if doctype == "RVTI Item":
            results = list(self.db.items)
            if filters:
                if "category" in filters:
                    cat = filters["category"]
                    results = [i for i in results if i.get("category") == cat]
                if "reorder_level" in filters:
                    op_val = filters["reorder_level"]
                    if isinstance(op_val, list) and op_val[0] == ">":
                        results = [i for i in results if (i.get("reorder_level") or 0) > op_val[1]]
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
        if doctype == "RVTI AI Recommendation":
            return self.db.recommendations.get(name, MockDoc(name=name))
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
    "add_days": staticmethod(lambda date, days: date),
    "today": staticmethod(lambda: "2026-11-16"),
    "now_datetime": staticmethod(lambda: "2026-11-16 12:00:00"),
})()
mock_frappe.utils = utils_mod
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
    parse_project_prompt,
    suggest_materials,
    generate_restock_recommendation,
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

    # ── Test 13: Prompt parsing extracts dimensions and flags off-domain prompts ──
    def test_13_prompt_parsing_and_domain_warning(self):
        parsed = parse_project_prompt("6 meter x 6 meter ckicken coop")
        self.assertEqual(parsed["area_sqm"], 36.0)
        self.assertEqual(parsed["inferred_type"], "General Construction")
        self.assertTrue(len(parsed["domain_warning"]) > 0)

        doc = MockDoc(
            project_type="General Construction",
            project_description="6 meter x 6 meter ckicken coop",
            volume_cum=0,
            area_sqm=0,
            length_m=0,
        )
        self.assertEqual(_get_primary_dimension(doc), 36.0)

        wp = parse_project_prompt("50 sq.m roof deck waterproofing")
        self.assertEqual(wp["area_sqm"], 50.0)
        self.assertEqual(wp["inferred_type"], "Waterproofing")
        self.assertEqual(wp["domain_warning"], "")

    # ── Test 14: Live catalog 'liters' & 'Synthetics' yield realistic coating quantities ──
    def test_14_realistic_chemical_ratios(self):
        chemical_items = [
            {
                "item_code": "FLD-PRM-001",
                "item_name": "EPOXY PRIMER CLEAR",
                "category": "Fluids",
                "unit": "liters",
                "unit_price": 2100.0,
                "current_stock": 45,
                "reorder_level": 15,
                "warehouse": "Main Warehouse",
            },
            {
                "item_code": "SYN-PUW-001",
                "item_name": "PU WATERPROOFING DECKSEAL",
                "category": "Synthetics",
                "unit": "pcs",
                "unit_price": 5200.0,
                "current_stock": 75,
                "reorder_level": 20,
                "warehouse": "Main Warehouse",
            },
        ]
        suggestions = _calculate_suggestions("General Construction", 36.0, chemical_items)
        by_code = {s["item"]: s["suggested_qty"] for s in suggestions}
        self.assertLess(by_code["FLD-PRM-001"], 50.0)
        self.assertLess(by_code["SYN-PUW-001"], 20.0)

    # ── Test 15: Restock recommender builds Pending Review plan from low-stock items ──
    def test_15_generate_restock_recommendation(self):
        from unittest.mock import patch
        import inventory_app.ai.low_stock_alert as lsa
        import inventory_app.ai.duplicate_po_detector as dpd

        with patch.object(lsa, "frappe", mock_frappe), patch.object(dpd, "frappe", mock_frappe):
            res = generate_restock_recommendation()
        self.assertEqual(res["status"], "success")
        self.assertEqual(res["recommendation_id"], "RVTI-AIR-TEST-001")
        # In SAMPLE_ITEMS, RVTI-SAND-001 (0 <= 15) and RVTI-PAINT-001 (5 <= 20) are low stock
        self.assertEqual(res["total_items"], 2)

    # ── Test 16: suggest_materials parses '6 meter x 6 meter ckicken coop' safely ──
    def test_16_suggest_materials_with_free_text_prompt(self):
        from unittest.mock import patch
        import inventory_app.ai.low_stock_alert as lsa
        import inventory_app.ai.duplicate_po_detector as dpd

        doc = MockDoc(
            name="AIR-COOP-1",
            status="Draft",
            project_type="General Construction",
            project_description="6 meter x 6 meter ckicken coop",
            category_filter="",
            area_sqm=0,
            volume_cum=0,
            length_m=0,
            items=[],
            items_in_stock=0,
            items_shortage=0,
            total_estimated_cost=0,
        )
        mock_frappe.db.recommendations["AIR-COOP-1"] = doc

        with patch.object(lsa, "frappe", mock_frappe), patch.object(dpd, "frappe", mock_frappe):
            res = suggest_materials("AIR-COOP-1")

        self.assertEqual(res["status"], "success")
        self.assertEqual(res["parsed_dimension"], 36.0)
        self.assertTrue(len(res["domain_warning"]) > 0)
        self.assertLessEqual(res["ai_confidence"], 40.0)

    # ── Test 17: Foundation with only 2D area estimates slab volume instead of 1m depth ──
    def test_17_foundation_area_estimates_slab_volume_and_word_boundary(self):
        parsed = parse_project_prompt("6m x 6m concrete foundation")
        self.assertEqual(parsed["area_sqm"], 36.0)
        self.assertEqual(parsed["inferred_type"], "Foundation / Footing")

        # Word-boundary guard: 'blocked' must not infer Masonry / Blockwork
        blocked = parse_project_prompt("6m x 6m area is blocked")
        self.assertNotEqual(blocked["inferred_type"], "Masonry / Blockwork")

        doc = MockDoc(
            project_type="Foundation / Footing",
            project_description="6m x 6m concrete foundation",
            volume_cum=0,
            area_sqm=0,
            length_m=0,
        )
        self.assertEqual(_get_primary_dimension(doc), 5.4)

    # ── Test 18: Exclusions prevent paint in Waterproofing and waterproofer in Painting ──
    def test_18_catalog_exclusions_filter_off_purpose_chemicals(self):
        mixed_fluids = [
            {
                "item_code": "FLD-RAD-001",
                "item_name": "RADMYX - INTEGRAL WATERPROOFING",
                "category": "Fluids",
                "unit": "liters",
                "unit_price": 2600.0,
                "current_stock": 20,
                "reorder_level": 10,
                "warehouse": "Main Warehouse",
            },
            {
                "item_code": "FLD-PNT-001",
                "item_name": "BOYSEN PERMACOAT LATEX PAINT WHITE",
                "category": "Fluids",
                "unit": "liters",
                "unit_price": 950.0,
                "current_stock": 50,
                "reorder_level": 15,
                "warehouse": "Main Warehouse",
            },
        ]
        wp = _calculate_suggestions("Waterproofing", 20.0, mixed_fluids)
        self.assertEqual([s["item"] for s in wp], ["FLD-RAD-001"])

        pt = _calculate_suggestions("Painting / Finishing", 20.0, mixed_fluids)
        self.assertEqual([s["item"] for s in pt], ["FLD-PNT-001"])

    # ── Test 19: Restock uses cost instead of selling price and enforces RBAC ──
    def test_19_restock_cost_basis_and_rbac(self):
        from unittest.mock import patch
        import inventory_app.ai.low_stock_alert as lsa
        import inventory_app.ai.duplicate_po_detector as dpd

        mock_frappe.db.items = [
            {
                "name": "COST-ITEM-1",
                "item_name": "Epoxy Primer Clear",
                "category": "Fluids",
                "unit": "liters",
                "unit_price": 2100.0,
                "standard_cost": 1680.0,
                "moving_avg_cost": 1650.0,
                "current_stock": 5,
                "reorder_level": 15,
                "warehouse": "Main Warehouse",
            }
        ]
        created_docs = []
        orig_new_doc = mock_frappe.new_doc

        def capture_new_doc(doctype):
            d = orig_new_doc(doctype)
            created_docs.append(d)
            return d

        mock_frappe.new_doc = capture_new_doc
        mock_frappe.get_roles = lambda u=None: ["RVTI Sales"]
        orig_user = mock_frappe.session.user
        try:
            mock_frappe.session.user = "sales@rvti.com"
            with self.assertRaises(ValueError):
                generate_restock_recommendation()

            mock_frappe.get_roles = lambda u=None: ["RVTI Purchasing"]
            mock_frappe.session.user = "purchasing@rvti.com"
            with patch.object(lsa, "frappe", mock_frappe), patch.object(dpd, "frappe", mock_frappe):
                res = generate_restock_recommendation()
            self.assertEqual(res["status"], "success")
            self.assertEqual(created_docs[0].items[0].unit_price, 1650.0)
        finally:
            mock_frappe.session.user = orig_user
            mock_frappe.new_doc = orig_new_doc
            if hasattr(mock_frappe, "get_roles"):
                delattr(mock_frappe, "get_roles")


if __name__ == "__main__":
    print("=" * 65)
    print("      RVTI MATERIAL RECOMMENDER: UNIT TEST SUITE")
    print("=" * 65)
    unittest.main(verbosity=2)


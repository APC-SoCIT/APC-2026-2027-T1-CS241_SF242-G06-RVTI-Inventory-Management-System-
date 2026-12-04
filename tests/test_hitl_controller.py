"""
RVTI HITL Controller — Unit Test Suite
=======================================
Tests the Human-in-the-Loop approval, rejection, and editing lifecycle.

Mapped to paper Use Cases:
  - UC-03-TC03: Human reviews and edits AI suggestions before approval
  - UC-04-TC04: Approval triggers downstream stock/PO actions
"""

import sys
import os
import unittest

# =====================================================================
# 1. Mock Frappe Environment
# =====================================================================

class MockDB:
    def __init__(self):
        self.docs = {}

    def exists(self, doctype, name):
        return name in self.docs

    def commit(self):
        pass


class MockChildRow:
    def __init__(self, **kwargs):
        for k, v in kwargs.items():
            setattr(self, k, v)

    def get(self, key, default=None):
        return getattr(self, key, default)


class MockDoc:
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
                self.items.append(MockChildRow(**value))
            else:
                self.items.append(value)

    def save(self, ignore_permissions=False):
        mock_frappe.db.docs[self.name] = self

    def insert(self, ignore_permissions=False):
        mock_frappe.db.docs[self.name] = self
        return self


class MockFrappe:
    def __init__(self):
        self.db = MockDB()
        self.session = type("Session", (), {"user": "purchasing@rvti.test"})()
        self.PermissionError = Exception
        self._new_doc_counter = 0

    def throw(self, msg, exc=None):
        raise ValueError(msg)

    def get_doc(self, doctype, name=None):
        if name and name in self.db.docs:
            return self.db.docs[name]
        return MockDoc(name=name)

    def new_doc(self, doctype):
        self._new_doc_counter += 1
        doc = MockDoc(name=f"{doctype}-NEW-{self._new_doc_counter}", doctype=doctype)
        doc.items = []
        return doc

    def get_all(self, *args, **kwargs):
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
    "add_days": staticmethod(lambda d, n: d),
    "today": staticmethod(lambda: "2026-11-16"),
    "now_datetime": staticmethod(lambda: "2026-11-16 12:00:00"),
})()
mock_frappe.utils = utils_mod
sys.modules["frappe"] = mock_frappe
sys.modules["frappe.model"] = type("mod", (), {})()
sys.modules["frappe.model.document"] = type("mod", (), {"Document": object})()
sys.modules["frappe.utils"] = utils_mod


sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "inventory_app")))
from inventory_app.ai.hitl_controller import (
    approve_recommendation,
    reject_recommendation,
    update_recommendation_item,
)


# =====================================================================
# 2. Test Fixtures
# =====================================================================

def make_test_recommendation(name="AIR-TEST-001", status="Pending Review"):
    """Create a mock AI Recommendation with 3 sample items."""
    doc = MockDoc(
        name=name,
        status=status,
        project_type="Foundation / Footing",
        items=[],
        reviewed_by=None,
        review_date=None,
        review_remarks="",
    )
    doc.items = [
        MockChildRow(
            item="RVTI-CEMENT-001", item_name="Portland Cement",
            suggested_qty=90, approved_qty=90, unit="bags",
            current_stock=500, warehouse="Main Warehouse",
            stock_status="Sufficient", shortage_qty=0,
            unit_price=250, estimated_cost=22500, source="AI Suggested",
        ),
        MockChildRow(
            item="RVTI-SAND-001", item_name="Washed Sand",
            suggested_qty=5, approved_qty=5, unit="m³",
            current_stock=0, warehouse="Main Warehouse",
            stock_status="Shortage", shortage_qty=5,
            unit_price=1200, estimated_cost=6000, source="AI Suggested",
        ),
        MockChildRow(
            item="RVTI-REBAR-001", item_name="Steel Rebar",
            suggested_qty=120, approved_qty=120, unit="pcs",
            current_stock=200, warehouse="Main Warehouse",
            stock_status="Sufficient", shortage_qty=0,
            unit_price=180, estimated_cost=21600, source="AI Suggested",
        ),
    ]
    mock_frappe.db.docs[name] = doc
    return doc


# =====================================================================
# 3. Unit Tests
# =====================================================================

class TestHITLController(unittest.TestCase):

    def setUp(self):
        mock_frappe.db.docs = {}
        mock_frappe._new_doc_counter = 0

    # ── Test 1: Approve a pending recommendation ──
    def test_01_approve_recommendation(self):
        print("\n[TEST 1] Approving a Pending Review recommendation...")
        make_test_recommendation()
        result = approve_recommendation("AIR-TEST-001", reviewer_remarks="Looks good.")

        self.assertEqual(result["status"], "success")
        self.assertIn(result["recommendation_status"], ("Approved", "Partially Approved"))
        self.assertGreater(result["items_dispatched"], 0)
        print(f"  -> Status: {result['recommendation_status']}")
        print(f"  -> Items dispatched: {result['items_dispatched']}")
        print(f"  -> Items needing PO: {result['items_needing_po']}")
        print(f"  -> Stock entry created: {result['stock_entry']} ✓")

    # ── Test 2: Cannot approve a Draft recommendation ──
    def test_02_cannot_approve_draft(self):
        print("\n[TEST 2] Cannot approve a Draft recommendation...")
        make_test_recommendation(name="AIR-DRAFT", status="Draft")
        with self.assertRaises(ValueError) as ctx:
            approve_recommendation("AIR-DRAFT")
        self.assertIn("Pending Review", str(ctx.exception))
        print(f"  -> Correctly blocked: {ctx.exception} ✓")

    # ── Test 3: Cannot approve an already approved recommendation ──
    def test_03_cannot_approve_twice(self):
        print("\n[TEST 3] Cannot approve an already approved recommendation...")
        make_test_recommendation(name="AIR-APPROVED", status="Approved")
        with self.assertRaises(ValueError):
            approve_recommendation("AIR-APPROVED")
        print("  -> Double-approval correctly blocked ✓")

    # ── Test 4: Reject a recommendation ──
    def test_04_reject_recommendation(self):
        print("\n[TEST 4] Rejecting a recommendation...")
        make_test_recommendation(name="AIR-REJECT")
        result = reject_recommendation("AIR-REJECT", reason="Budget constraints.")

        self.assertEqual(result["status"], "success")
        doc = mock_frappe.db.docs["AIR-REJECT"]
        self.assertEqual(doc.status, "Rejected")
        self.assertEqual(doc.review_remarks, "Budget constraints.")
        print(f"  -> Status: Rejected ✓")
        print(f"  -> Remarks saved: '{doc.review_remarks}' ✓")

    # ── Test 5: Cannot reject a non-pending recommendation ──
    def test_05_cannot_reject_approved(self):
        print("\n[TEST 5] Cannot reject an already approved recommendation...")
        make_test_recommendation(name="AIR-DONE", status="Approved")
        with self.assertRaises(ValueError):
            reject_recommendation("AIR-DONE")
        print("  -> Rejection of approved recommendation correctly blocked ✓")

    # ── Test 6: Update a line item (human edits approved_qty) ──
    def test_06_update_recommendation_item(self):
        print("\n[TEST 6] Human edits approved quantity for a line item...")
        make_test_recommendation(name="AIR-EDIT")
        result = update_recommendation_item("AIR-EDIT", item_idx=1, approved_qty=50)

        self.assertEqual(result["status"], "success")
        self.assertEqual(result["approved_qty"], 50)
        self.assertEqual(result["item"], "RVTI-CEMENT-001")
        print(f"  -> Cement approved_qty changed: 90 → {result['approved_qty']} ✓")

        # Verify source is marked as "User Edited"
        doc = mock_frappe.db.docs["AIR-EDIT"]
        self.assertEqual(doc.items[0].source, "User Edited")
        print(f"  -> Source tag: '{doc.items[0].source}' ✓")

    # ── Test 7: Editing recalculates stock status ──
    def test_07_edit_recalculates_stock_status(self):
        print("\n[TEST 7] Editing qty recalculates stock status...")
        make_test_recommendation(name="AIR-RECALC")

        # Sand has 0 stock. Set approved to 10 → still Shortage
        result = update_recommendation_item("AIR-RECALC", item_idx=2, approved_qty=10)
        self.assertEqual(result["stock_status"], "Shortage")
        self.assertEqual(result["shortage_qty"], 10)
        print(f"  -> Sand (0 stock, 10 approved) → Shortage, shortage=10 ✓")

    # ── Test 8: Cannot edit items in Approved recommendation ──
    def test_08_cannot_edit_approved(self):
        print("\n[TEST 8] Cannot edit items in an Approved recommendation...")
        make_test_recommendation(name="AIR-LOCKED", status="Approved")
        with self.assertRaises(ValueError):
            update_recommendation_item("AIR-LOCKED", item_idx=1, approved_qty=10)
        print("  -> Edit blocked for approved recommendation ✓")

    # ── Test 9: Invalid item index ──
    def test_09_invalid_item_index(self):
        print("\n[TEST 9] Invalid item index raises error...")
        make_test_recommendation(name="AIR-IDX")
        with self.assertRaises(ValueError):
            update_recommendation_item("AIR-IDX", item_idx=99, approved_qty=10)
        print("  -> Invalid index correctly rejected ✓")

    # ── Test 10: Cannot approve empty recommendation ──
    def test_10_cannot_approve_empty(self):
        print("\n[TEST 10] Cannot approve recommendation with no items...")
        doc = MockDoc(name="AIR-EMPTY", status="Pending Review", items=[],
                      reviewed_by=None, review_date=None, review_remarks="")
        mock_frappe.db.docs["AIR-EMPTY"] = doc

        with self.assertRaises(ValueError) as ctx:
            approve_recommendation("AIR-EMPTY")
        self.assertIn("empty", str(ctx.exception).lower())
        print("  -> Empty recommendation approval correctly blocked ✓")

    # ── Test 11: Shortage items are flagged for PO ──
    def test_11_shortage_items_flagged_for_po(self):
        print("\n[TEST 11] Shortage items should be included in PO summary...")
        make_test_recommendation(name="AIR-PO")
        result = approve_recommendation("AIR-PO")

        self.assertGreater(result["items_needing_po"], 0)
        po_items = [p["item"] for p in result["po_summary"]]
        self.assertIn("RVTI-SAND-001", po_items)
        print(f"  -> PO summary includes: {po_items} ✓")

    # ── Test 12: Reviewer identity is recorded ──
    def test_12_reviewer_recorded(self):
        print("\n[TEST 12] Reviewer identity is recorded on approval...")
        make_test_recommendation(name="AIR-REV")
        approve_recommendation("AIR-REV", reviewer_remarks="Verified quantities.")
        doc = mock_frappe.db.docs["AIR-REV"]
        self.assertEqual(doc.reviewed_by, "purchasing@rvti.test")
        self.assertIsNotNone(doc.review_date)
        print(f"  -> Reviewed by: {doc.reviewed_by} ✓")
        print(f"  -> Review date: {doc.review_date} ✓")

    # ── Test 13: Inventory Restock approval queues PO without creating Material Issue ──
    def test_13_restock_approval_skips_dispatch(self):
        doc = make_test_recommendation(name="AIR-RESTOCK")
        doc.project_type = "Inventory Restock"
        result = approve_recommendation("AIR-RESTOCK", reviewer_remarks="Order restock")
        self.assertEqual(result["items_dispatched"], 0)
        self.assertIsNone(result["stock_entry"])
        self.assertEqual(result["items_needing_po"], 3)

    # ── Test 14: Unauthorized roles cannot approve/reject/edit HITL recommendations ──
    def test_14_hitl_role_enforcement(self):
        make_test_recommendation(name="AIR-RBAC")
        mock_frappe.get_roles = lambda u=None: ["RVTI Sales"]
        try:
            with self.assertRaises(ValueError):
                approve_recommendation("AIR-RBAC")
            with self.assertRaises(ValueError):
                reject_recommendation("AIR-RBAC", "nope")
            with self.assertRaises(ValueError):
                update_recommendation_item("AIR-RBAC", 1, 10)
            mock_frappe.get_roles = lambda u=None: ["RVTI Purchasing"]
            res = approve_recommendation("AIR-RBAC", "Approved by Purchasing")
            self.assertEqual(res["status"], "success")
        finally:
            if hasattr(mock_frappe, "get_roles"):
                delattr(mock_frappe, "get_roles")

    # ── Test 15: Reviewers can skip unwanted lines with approved_qty=0; all-zero blocks approval ──
    def test_15_skip_zero_qty_line_and_block_all_zero(self):
        make_test_recommendation(name="AIR-SKIP")
        res = update_recommendation_item("AIR-SKIP", item_idx=3, approved_qty=0)
        self.assertEqual(res["approved_qty"], 0.0)

        app_res = approve_recommendation("AIR-SKIP")
        self.assertEqual(app_res["recommendation_status"], "Partially Approved")
        self.assertEqual(app_res["items_dispatched"], 1)  # Only Cement dispatched; Rebar (0) skipped

        make_test_recommendation(name="AIR-ZERO")
        for idx in (1, 2, 3):
            update_recommendation_item("AIR-ZERO", item_idx=idx, approved_qty=0)
        with self.assertRaises(ValueError):
            approve_recommendation("AIR-ZERO")

        with self.assertRaises(ValueError):
            update_recommendation_item("AIR-ZERO", item_idx=1, approved_qty=-5)

    # ── Test 16: Dispatch skips creating an empty Stock Entry if stock dropped to 0 ──
    def test_16_zero_dispatchable_stock_returns_none_stock_entry(self):
        doc = make_test_recommendation(name="AIR-NOSTOCK")
        doc.items = [
            MockChildRow(
                item="RVTI-CEMENT-001", item_name="Portland Cement",
                suggested_qty=10, approved_qty=10, unit="bags",
                current_stock=0, warehouse="Main Warehouse",
                stock_status="Partial", shortage_qty=10,
                unit_price=250, estimated_cost=2500, source="AI Suggested",
            )
        ]
        res = approve_recommendation("AIR-NOSTOCK")
        self.assertIsNone(res["stock_entry"])
        self.assertEqual(res["items_dispatched"], 0)
        self.assertEqual(res["items_needing_po"], 1)


if __name__ == "__main__":
    print("=" * 65)
    print("      RVTI HITL CONTROLLER: UNIT TEST SUITE")
    print("=" * 65)
    unittest.main(verbosity=2)

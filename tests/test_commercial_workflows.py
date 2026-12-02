"""Tests for the commercial workflows: purchase orders, GRNs (UC-02) and sales invoices (UC-05).

Run:  python tests/test_commercial_workflows.py

Frappe is not installed here, so these run against a small in-memory stand-in for it. They test
the business rules and the workflow code, not Frappe itself. Please also try the real forms on
a bench site after `bench migrate`.
"""
import copy
import json
import os
import sys
import types
import unittest
from datetime import datetime

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
APP = os.path.join(ROOT, "inventory_app")
DOCTYPE_DIR = os.path.join(APP, "inventory_app", "rvti_inventory_app", "doctype")


# =====================================================================
# 1. A tiny in-memory Frappe
# =====================================================================
class Flags(types.SimpleNamespace):
    def __getattr__(self, name):  # unset flags read as None, like frappe._dict
        return None


class Row:
    def __init__(self, data, idx):
        self.__dict__.update(data)
        self.idx = idx

    def __getattr__(self, name):
        if name.startswith("_"):
            raise AttributeError(name)
        return None

    def get(self, key, default=None):
        return self.__dict__.get(key, default)

    def as_dict(self):
        d = dict(self.__dict__)
        d.pop("idx", None)
        return d


class FrappeError(ValueError):
    pass


class Store:
    """The 'database'."""
    def __init__(self):
        self.reset()

    def reset(self):
        self.docs = {}      # (doctype, name) -> dict
        self.counters = {}
        self.stock_logs = []

    # frappe.db API
    def get_value(self, doctype, name, fields, as_dict=False, for_update=False):
        data = self.docs.get((doctype, name))
        if data is None:
            return None
        if isinstance(fields, str):
            return data.get(fields)
        if as_dict:
            return types.SimpleNamespace(**{f: data.get(f) for f in fields})
        return tuple(data.get(f) for f in fields)

    def set_value(self, doctype, name, fields, value=None):
        if isinstance(fields, str):
            fields = {fields: value}
        self.docs[(doctype, name)].update(fields)

    def exists(self, doctype, name):
        return (doctype, name) in self.docs

    def commit(self):
        pass

    def get_single_value(self, *a):
        return None

    def set_single_value(self, *a):
        pass


store = Store()
REGISTRY = {}  # doctype name -> controller class
mock_frappe = types.ModuleType("frappe")
mock_frappe.db = store
mock_frappe.session = types.SimpleNamespace(user="Administrator")
mock_frappe.PermissionError = PermissionError
mock_frappe.role_map = {}
mock_frappe.whitelist = lambda *a, **k: (lambda f: f)
mock_frappe._ = lambda s: s


def _throw(msg, exc=None):
    raise FrappeError(msg)


def _get_roles(user=None):
    user = user or mock_frappe.session.user
    return mock_frappe.role_map.get(user, ["Administrator"] if user == "Administrator" else [])


class Document:
    def __init__(self, data=None):
        self.flags = Flags()
        self._saved = False
        self._before = None
        for key, value in (data or {}).items():
            if isinstance(value, list) and value and isinstance(value[0], dict):
                value = [Row(v, i + 1) for i, v in enumerate(value)]
            setattr(self, key, value)

    def __getattr__(self, name):
        # Frappe documents read unset fields as None. Private names still raise.
        if name.startswith("_"):
            raise AttributeError(name)
        return None

    # -- dict-like helpers used by controllers
    def get(self, key, default=None):
        return getattr(self, key, default)

    def set(self, key, value):
        setattr(self, key, value)

    def is_new(self):
        return not self._saved

    def get_doc_before_save(self):
        return self._before

    def _to_dict(self):
        out = {}
        for k, v in self.__dict__.items():
            if k in ("flags", "_saved", "_before"):
                continue
            out[k] = [r.as_dict() for r in v] if isinstance(v, list) and v and isinstance(v[0], Row) else copy.deepcopy(v)
        return out

    def _autoname(self):
        series = getattr(self, "naming_series", None)
        if not series:
            self.name = f"{self.doctype}-{len(store.docs) + 1}"
            return
        prefix = series.split(".YYYY.")[0]
        n = store.counters[prefix] = store.counters.get(prefix, 0) + 1
        self.name = f"{prefix}{datetime.now().year}-{n:04d}"

    def insert(self, ignore_permissions=False):
        self._autoname()
        self._before = None
        self._run_validate()
        self._saved = True
        store.docs[(self.doctype, self.name)] = self._to_dict()
        return self

    def save(self, ignore_permissions=False):
        self._before = load_doc(self.doctype, self.name)
        self._run_validate()
        store.docs[(self.doctype, self.name)] = self._to_dict()
        return self

    def _run_validate(self):
        validate = getattr(type(self), "validate", None)
        if validate:
            validate(self)

    def reload(self):
        fresh = load_doc(self.doctype, self.name)
        flags = self.flags
        self.__dict__.clear()
        self.__dict__.update(fresh.__dict__)
        self.flags = flags


def load_doc(doctype, name):
    data = store.docs.get((doctype, name))
    if data is None:
        raise FrappeError(f"{doctype} {name} not found")
    cls = REGISTRY.get(doctype, Document)
    doc = cls(copy.deepcopy(data))
    doc._saved = True
    return doc


def _get_doc(*args, **kwargs):
    if args and isinstance(args[0], dict):
        data = dict(args[0])
        return REGISTRY.get(data["doctype"], Document)(data)
    return load_doc(args[0], args[1])


mock_frappe.get_doc = _get_doc
mock_frappe.throw = _throw
mock_frappe.get_roles = _get_roles
mock_frappe.has_permission = lambda *a, **k: True
mock_frappe.log_error = lambda *a, **k: None
mock_frappe.clear_cache = lambda *a, **k: None


def _is_ours(name):
    return name == "frappe" or name.startswith("frappe.") or name == "inventory_app" or name.startswith("inventory_app.")


_SAVED_MODULES = {}


def _install_mock():
    """Swap in this stand-in for frappe and import the app against it. The modules that were
    there before (for example from tests/test_auth_rbac.py in the same run) are put back at
    the end of the imports, so the two test files do not disturb each other."""
    for name in [m for m in sys.modules if _is_ours(m)]:
        _SAVED_MODULES[name] = sys.modules.pop(name)
    model = types.ModuleType("frappe.model")
    document = types.ModuleType("frappe.model.document")
    document.Document = Document
    utils = types.ModuleType("frappe.utils")
    utils.flt = lambda v, p=None: float(v or 0)
    utils.now_datetime = datetime.now
    utils.nowdate = lambda: datetime.now().strftime("%Y-%m-%d")
    password = types.ModuleType("frappe.utils.password")
    password.update_password = lambda *a, **k: None
    sys.modules.update({
        "frappe": mock_frappe, "frappe.model": model, "frappe.model.document": document,
        "frappe.utils": utils, "frappe.utils.password": password,
    })
    sys.path.insert(0, APP)


_install_mock()
from inventory_app import rules  # noqa: E402
from inventory_app.auth import (  # noqa: E402
    RBAC_MATRIX, ROLE_ACCOUNTING, ROLE_ADMIN, ROLE_PURCHASING, ROLE_SALES, ROLE_WAREHOUSING,
)
from inventory_app.rvti_inventory_app.doctype.rvti_grn import rvti_grn as grn_module  # noqa: E402
from inventory_app.rvti_inventory_app.doctype.rvti_purchase_order.rvti_purchase_order import RVTIPurchaseOrder  # noqa: E402
from inventory_app.rvti_inventory_app.doctype.rvti_sales_invoice import rvti_sales_invoice as si_module  # noqa: E402

def _restore_modules():
    for name in [m for m in sys.modules if _is_ours(m)]:
        del sys.modules[name]
    sys.modules.update(_SAVED_MODULES)
    if APP in sys.path:
        sys.path.remove(APP)


_restore_modules()

REGISTRY.update({
    "RVTI Purchase Order": RVTIPurchaseOrder,
    "RVTI GRN": grn_module.RVTIGRN,
    "RVTI Sales Invoice": si_module.RVTISalesInvoice,
})

PURCH, WH, SALES, ACCT, ADMIN = "purch@rvti.com", "wh@rvti.com", "sales@rvti.com", "acct@rvti.com", "admin@rvti.com"
ROLES = {PURCH: [ROLE_PURCHASING], WH: [ROLE_WAREHOUSING], SALES: [ROLE_SALES], ACCT: [ROLE_ACCOUNTING], ADMIN: [ROLE_ADMIN]}


def as_user(user):
    mock_frappe.role_map = dict(ROLES)
    mock_frappe.session.user = user


def seed():
    store.reset()
    store.docs[("RVTI Supplier", "Acme Aggregates")] = {"supplier_name": "Acme Aggregates", "payment_terms": "30 Days"}
    store.docs[("RVTI Customer", "BuildCo")] = {"customer_name": "BuildCo", "billing_address": "1 Main St"}
    store.docs[("RVTI Warehouse", "Main")] = {"warehouse_name": "Main"}
    store.docs[("RVTI Item", "CEM")] = {"item_code": "CEM", "item_name": "Cement", "unit": "bags", "unit_price": 250.0,
                                        "current_stock": 100.0, "reorder_level": 20.0, "status": "In Stock"}
    store.docs[("RVTI Item", "SAND")] = {"item_code": "SAND", "item_name": "Sand", "unit": "m³", "unit_price": 50.0,
                                         "current_stock": 10.0, "reorder_level": 5.0, "status": "In Stock"}


def stock(item):
    return store.docs[("RVTI Item", item)]["current_stock"]


def make_po(lines=(("CEM", 50, 240.0), ("SAND", 20, 45.0)), user=PURCH, issue=True):
    as_user(user)
    po = mock_frappe.get_doc({
        "doctype": "RVTI Purchase Order", "naming_series": "RVTI-PO-.YYYY.-.####", "supplier": "Acme Aggregates",
        "items": [{"item": i, "qty": q, "unit_price": p, "received_qty": 0} for i, q, p in lines],
    }).insert()
    if issue:
        po.submit_for_approval()
        po.approve()
    return po


def make_grn(po, received, user=PURCH, rejected=None, condition=None, submit=True):
    """received: {item: qty}. Builds the GRN the way the form does, from get_po_items."""
    as_user(user)
    rows = grn_module.get_po_items(po.name)["items"]
    for r in rows:
        if r["item"] in received:
            r["received_qty"] = received[r["item"]]
        r["rejected_qty"] = (rejected or {}).get(r["item"], 0)
        r["condition"] = (condition or {}).get(r["item"], "Good")
    rows = [r for r in rows if r["item"] in received]
    grn = mock_frappe.get_doc({
        "doctype": "RVTI GRN", "naming_series": "RVTI-GRN-.YYYY.-.####", "purchase_order": po.name,
        "warehouse": "Main", "items": rows,
    }).insert()
    if submit:
        grn.submit_for_acknowledgment()
    return grn


def make_invoice(lines, user=SALES):
    as_user(user)
    return mock_frappe.get_doc({
        "doctype": "RVTI Sales Invoice", "naming_series": "RVTI-SI-.YYYY.-.####", "customer": "BuildCo", "warehouse": "Main",
        "items": [{"item": i, "qty": q, "unit_price": p} for i, q, p in lines],
    }).insert()


def stock_logs(entry_type=None):
    return [d for (dt, _), d in store.docs.items() if dt == "RVTI Stock Entry" and (not entry_type or d["entry_type"] == entry_type)]


# =====================================================================
# 2. Pure rules
# =====================================================================
class TestRules(unittest.TestCase):
    def test_01_exact_delivery_has_no_flags(self):
        r = rules.compare_delivery_line(50, 0, 50)
        self.assertEqual((r["flags"], r["accepted"], r["outstanding"]), ([], 50, 50))

    def test_02_shortage(self):
        r = rules.compare_delivery_line(50, 0, 40)
        self.assertEqual(r["flags"], ["Shortage"])
        self.assertIn("Shortage of 10", r["summary"])

    def test_03_over_delivery(self):
        r = rules.compare_delivery_line(50, 0, 60)
        self.assertEqual(r["flags"], ["Over-delivery"])
        self.assertEqual(r["accepted"], 60)

    def test_04_damaged_goods_reduce_accepted(self):
        r = rules.compare_delivery_line(50, 0, 50, rejected=5, condition="Damaged")
        self.assertEqual(r["flags"], ["Damaged"])
        self.assertEqual(r["accepted"], 45)

    def test_05_shortage_and_damage_together(self):
        r = rules.compare_delivery_line(50, 0, 40, rejected=4)
        self.assertEqual(r["flags"], ["Shortage", "Damaged"])

    def test_06_earlier_deliveries_count(self):
        # 30 already accepted, 20 outstanding: 20 arriving is a match
        self.assertEqual(rules.compare_delivery_line(50, 30, 20)["flags"], [])
        self.assertEqual(rules.compare_delivery_line(50, 30, 25)["flags"], ["Over-delivery"])

    def test_07_impossible_quantities(self):
        self.assertIsNotNone(rules.validate_delivery_line(10, 11))
        self.assertIsNotNone(rules.validate_delivery_line(-1, 0))
        self.assertIsNone(rules.validate_delivery_line(10, 10))

    def test_08_stock_shortfalls_and_aggregation(self):
        want = rules.aggregate_quantities([("A", 5), ("A", 6), ("B", 1)])
        self.assertEqual(want, {"A": 11.0, "B": 1.0})
        self.assertEqual(rules.stock_shortfalls(want, {"A": 10, "B": 1}), [("A", 11.0, 10.0)])

    def test_09_item_status(self):
        self.assertEqual(rules.item_status(0, 5), "Out of Stock")
        self.assertEqual(rules.item_status(5, 5), "Low Stock")
        self.assertEqual(rules.item_status(6, 5), "In Stock")
        self.assertEqual(rules.item_status(0, 5, "In Transit"), "In Transit")


# =====================================================================
# 3. Purchase order
# =====================================================================
class TestPurchaseOrder(unittest.TestCase):
    def setUp(self):
        seed()

    def test_10_new_po_is_draft_with_totals(self):
        po = make_po(issue=False)
        self.assertEqual(po.status, "Draft")
        self.assertEqual(po.total_qty, 70)
        self.assertEqual(po.total_amount, 50 * 240 + 20 * 45)

    def test_11_full_workflow_records_approver(self):
        po = make_po(issue=False)
        po.submit_for_approval()
        self.assertEqual((po.status, po.submitted_by), ("Pending Approval", PURCH))
        po.approve()
        self.assertEqual((po.status, po.approved_by), ("Issued", PURCH))
        self.assertIsNotNone(po.approved_on)
        self.assertEqual(store.docs[("RVTI Purchase Order", po.name)]["status"], "Issued")

    def test_12_reject_needs_reason_then_reopen(self):
        po = make_po(issue=False)
        po.submit_for_approval()
        with self.assertRaises(FrappeError):
            po.reject("  ")
        po.reject("Price too high")
        self.assertEqual((po.status, po.rejection_reason), ("Rejected", "Price too high"))
        po.reopen()
        self.assertEqual((po.status, po.rejection_reason), ("Draft", None))

    def test_13_wrong_roles_are_blocked(self):
        po = make_po(issue=False)
        for user in (WH, SALES, ACCT):
            as_user(user)
            with self.assertRaises(FrappeError, msg=user):
                po.submit_for_approval()
        as_user(PURCH)
        po.submit_for_approval()
        for user in (WH, SALES, ACCT):
            as_user(user)
            with self.assertRaises(FrappeError, msg=user):
                po.approve()

    def test_14_status_cannot_skip_steps(self):
        po = make_po(issue=False)
        with self.assertRaises(FrappeError):
            po.approve()          # still Draft
        po.status = "Issued"      # editing the field by hand
        with self.assertRaises(FrappeError):
            po.save()

    def test_15_only_draft_can_be_edited(self):
        po = make_po()
        po.reload()
        po.items[0].qty = 999
        with self.assertRaises(FrappeError):
            po.save()

    def test_16_forged_status_from_the_browser_is_ignored(self):
        po = make_po(issue=False)          # Draft in the database
        forged = mock_frappe.get_doc("RVTI Purchase Order", po.name)
        forged.status = "Pending Approval"  # the browser claims it is pending
        as_user(PURCH)
        with self.assertRaises(FrappeError):
            forged.approve()

    def test_17_bad_lines_are_rejected(self):
        as_user(PURCH)
        for lines in ([("CEM", 0, 1)], [("CEM", 1, 1), ("CEM", 2, 1)], []):
            with self.assertRaises(FrappeError, msg=str(lines)):
                mock_frappe.get_doc({"doctype": "RVTI Purchase Order", "naming_series": "RVTI-PO-.YYYY.-.####",
                                     "supplier": "Acme Aggregates",
                                     "items": [{"item": i, "qty": q, "unit_price": p} for i, q, p in lines]}).insert()


# =====================================================================
# 4. GRN (UC-02)
# =====================================================================
class TestGRN(unittest.TestCase):
    def setUp(self):
        seed()

    def test_20_grn_needs_an_issued_po(self):
        po = make_po(issue=False)
        as_user(PURCH)
        with self.assertRaises(FrappeError):
            grn_module.get_po_items(po.name)

    def test_21_matching_delivery_has_no_mismatch_and_completes_po(self):
        po = make_po()
        grn = make_grn(po, {"CEM": 50, "SAND": 20})
        self.assertFalse(grn.has_mismatch)
        self.assertEqual(grn.status, "Pending Acknowledgment")
        self.assertEqual(stock("CEM"), 100)       # nothing added before sign-off
        as_user(PURCH)
        grn.acknowledge()
        self.assertEqual(grn.status, "Acknowledged")
        self.assertIsNotNone(grn.acknowledged_on)
        self.assertEqual(grn.acknowledged_by, PURCH)
        self.assertEqual((stock("CEM"), stock("SAND")), (150, 30))
        po.reload()
        self.assertEqual(po.status, "Completed")
        self.assertEqual([r.received_qty for r in po.items], [50, 20])
        logs = stock_logs("Receipt")
        self.assertEqual(len(logs), 1)
        self.assertEqual(logs[0]["reference_doc"], grn.name)
        self.assertEqual(logs[0]["total_qty"], 70)

    def test_22_shortage_is_flagged_and_needs_a_resolution(self):
        po = make_po()
        grn = make_grn(po, {"CEM": 40, "SAND": 20})
        self.assertTrue(grn.has_mismatch)
        self.assertIn("CEM: Shortage of 10", grn.mismatch_summary)
        as_user(PURCH)
        with self.assertRaises(FrappeError):
            grn.acknowledge()                                  # no decision
        with self.assertRaises(FrappeError):
            grn.acknowledge("Confirmed as Delivered", " ")     # no note
        with self.assertRaises(FrappeError):
            grn.acknowledge("Whatever", "note")                # not an allowed decision
        self.assertEqual(stock("CEM"), 100)
        grn.acknowledge("Resolved with Supplier", "Supplier will send 10 bags Friday")
        self.assertEqual((grn.status, grn.resolution), ("Acknowledged", "Resolved with Supplier"))
        self.assertEqual(stock("CEM"), 140)
        po.reload()
        self.assertEqual(po.status, "Issued")                  # CEM still short by 10
        self.assertEqual(po.items[0].received_qty, 40)

    def test_23_second_delivery_completes_the_po(self):
        po = make_po()
        first = make_grn(po, {"CEM": 40, "SAND": 20})
        as_user(PURCH)
        first.acknowledge("Resolved with Supplier", "rest to follow")
        second = make_grn(po, {"CEM": 10})
        self.assertFalse(second.has_mismatch)                  # 10 outstanding, 10 arrived
        as_user(PURCH)
        second.acknowledge()
        po.reload()
        self.assertEqual(po.status, "Completed")
        self.assertEqual(stock("CEM"), 150)

    def test_24_over_delivery_is_flagged(self):
        po = make_po()
        grn = make_grn(po, {"CEM": 60, "SAND": 20})
        self.assertTrue(grn.has_mismatch)
        self.assertIn("Over-delivery of 10", grn.mismatch_summary)

    def test_25_damaged_goods_are_not_added_to_stock(self):
        po = make_po()
        grn = make_grn(po, {"CEM": 50, "SAND": 20}, rejected={"CEM": 8}, condition={"CEM": "Damaged"})
        self.assertTrue(grn.has_mismatch)
        self.assertEqual(grn.items[0].accepted_qty, 42)
        as_user(PURCH)
        grn.acknowledge("Confirmed as Delivered", "8 bags torn, returned to driver")
        self.assertEqual(stock("CEM"), 142)
        po.reload()
        self.assertEqual(po.status, "Issued")                  # 8 bags still owed

    def test_26_only_the_head_of_purchasing_acknowledges(self):
        po = make_po()
        grn = make_grn(po, {"CEM": 50, "SAND": 20})
        for user in (WH, SALES, ACCT):
            as_user(user)
            with self.assertRaises(FrappeError, msg=user):
                grn.acknowledge()
        self.assertEqual(stock("CEM"), 100)

    def test_27_warehousing_cannot_create_workflow_steps(self):
        po = make_po()
        grn = make_grn(po, {"CEM": 50, "SAND": 20}, submit=False)
        as_user(WH)
        with self.assertRaises(FrappeError):
            grn.submit_for_acknowledgment()

    def test_28_cannot_acknowledge_twice(self):
        po = make_po()
        grn = make_grn(po, {"CEM": 50, "SAND": 20})
        as_user(PURCH)
        grn.acknowledge()
        with self.assertRaises(FrappeError):
            grn.acknowledge()
        self.assertEqual(stock("CEM"), 150)

    def test_29_bad_rows_are_rejected(self):
        po = make_po()
        as_user(PURCH)
        base = {"doctype": "RVTI GRN", "naming_series": "RVTI-GRN-.YYYY.-.####", "purchase_order": po.name, "warehouse": "Main"}
        bad = [
            [{"item": "CEM", "received_qty": 5, "rejected_qty": 6}],                       # rejected > received
            [{"item": "ZZZ", "received_qty": 5, "rejected_qty": 0}],                       # not on the PO
            [{"item": "CEM", "received_qty": 5}, {"item": "CEM", "received_qty": 5}],      # duplicate
            [{"item": "CEM", "received_qty": 0}],                                          # nothing received
        ]
        for rows in bad:
            with self.assertRaises(FrappeError, msg=str(rows)):
                mock_frappe.get_doc(dict(base, items=rows)).insert()

    def test_30_hidden_mismatch_is_recomputed_on_the_server(self):
        po = make_po()
        grn = make_grn(po, {"CEM": 40, "SAND": 20}, submit=False)
        grn.has_mismatch = 0              # the browser tries to hide the mismatch
        grn.mismatch_summary = ""
        as_user(PURCH)
        grn.save()
        self.assertTrue(grn.has_mismatch)

    def test_31_grn_is_locked_after_submission(self):
        po = make_po()
        grn = make_grn(po, {"CEM": 40, "SAND": 20})
        as_user(PURCH)
        grn.items[0].received_qty = 50
        with self.assertRaises(FrappeError):
            grn.save()

    def test_32_po_completed_by_another_grn_blocks_the_second(self):
        po = make_po()
        a = make_grn(po, {"CEM": 50, "SAND": 20})      # matches the PO when entered
        b = make_grn(po, {"CEM": 50, "SAND": 20})
        as_user(PURCH)
        a.acknowledge()                                # PO completes
        with self.assertRaises(FrappeError):
            b.acknowledge()                            # PO no longer Issued
        self.assertEqual(stock("CEM"), 150)

    def test_33_cancel_before_acknowledgment(self):
        po = make_po()
        grn = make_grn(po, {"CEM": 50, "SAND": 20})
        as_user(PURCH)
        grn.cancel_grn()
        self.assertEqual(grn.status, "Cancelled")
        with self.assertRaises(FrappeError):
            grn.acknowledge()
        self.assertEqual(stock("CEM"), 100)


# =====================================================================
# 5. Sales invoice (UC-05)
# =====================================================================
class TestSalesInvoice(unittest.TestCase):
    def setUp(self):
        seed()

    def test_40_issue_deducts_stock_and_logs_dispatch(self):
        inv = make_invoice([("CEM", 30, 260.0), ("SAND", 4, 55.0)])
        self.assertEqual((inv.status, inv.total_amount), ("Draft", 30 * 260 + 4 * 55))
        self.assertEqual(stock("CEM"), 100)
        as_user(SALES)
        inv.issue_invoice()
        self.assertEqual(inv.status, "Issued")
        self.assertEqual((stock("CEM"), stock("SAND")), (70, 6))
        self.assertEqual(inv.issued_by, SALES)
        logs = stock_logs("Dispatch")
        self.assertEqual((len(logs), logs[0]["reference_doc"], logs[0]["customer"]), (1, inv.name, "BuildCo"))
        self.assertTrue(inv.name.startswith("RVTI-SI-"))

    def test_41_insufficient_stock_blocks_the_sale(self):
        inv = make_invoice([("CEM", 30, 260.0), ("SAND", 11, 55.0)])   # only 10 SAND
        as_user(SALES)
        with self.assertRaises(FrappeError) as ctx:
            inv.issue_invoice()
        self.assertIn("SAND", str(ctx.exception))
        self.assertEqual((stock("CEM"), stock("SAND")), (100, 10))     # nothing deducted
        self.assertEqual(inv.status, "Draft")
        self.assertEqual(stock_logs(), [])

    def test_42_low_stock_status_updates(self):
        inv = make_invoice([("SAND", 5, 55.0)])
        as_user(ACCT)
        inv.issue_invoice()
        self.assertEqual(store.docs[("RVTI Item", "SAND")]["status"], "Low Stock")
        inv2 = make_invoice([("SAND", 5, 55.0)])
        inv2.issue_invoice()
        self.assertEqual(store.docs[("RVTI Item", "SAND")]["status"], "Out of Stock")

    def test_43_sales_and_accounting_issue_others_cannot(self):
        for user in (SALES, ACCT, ADMIN):
            seed()
            inv = make_invoice([("CEM", 1, 260.0)], user=user)
            as_user(user)
            inv.issue_invoice()
            self.assertEqual(inv.status, "Issued", user)
        for user in (PURCH, WH):
            seed()
            inv = make_invoice([("CEM", 1, 260.0)])
            as_user(user)
            with self.assertRaises(FrappeError, msg=user):
                inv.issue_invoice()
            self.assertEqual(stock("CEM"), 100)

    def test_44_cannot_issue_twice(self):
        inv = make_invoice([("CEM", 10, 260.0)])
        as_user(SALES)
        inv.issue_invoice()
        with self.assertRaises(FrappeError):
            inv.issue_invoice()
        self.assertEqual(stock("CEM"), 90)

    def test_45_issued_invoice_is_locked(self):
        inv = make_invoice([("CEM", 10, 260.0)])
        as_user(SALES)
        inv.issue_invoice()
        inv.items[0].qty = 1
        with self.assertRaises(FrappeError):
            inv.save()

    def test_46_accounting_cancels_and_stock_returns(self):
        inv = make_invoice([("CEM", 10, 260.0)])
        as_user(SALES)
        inv.issue_invoice()
        with self.assertRaises(FrappeError):
            inv.cancel_invoice("customer changed mind")   # Sales may not cancel
        as_user(ACCT)
        with self.assertRaises(FrappeError):
            inv.cancel_invoice("")                          # reason required
        inv.cancel_invoice("customer changed mind")
        self.assertEqual((inv.status, stock("CEM")), ("Cancelled", 100))
        self.assertEqual(len(stock_logs("Adjustment")), 1)

    def test_47_duplicate_or_empty_lines_rejected(self):
        as_user(SALES)
        for lines in ([("CEM", 1, 1.0), ("CEM", 2, 1.0)], [("CEM", 0, 1.0)], []):
            with self.assertRaises(FrappeError, msg=str(lines)):
                make_invoice(lines)

    def test_48_stock_check_adds_up_repeated_items(self):
        # the form blocks duplicate rows, but the stock check sums them anyway
        inv = make_invoice([("SAND", 6, 55.0)])
        row_class = type(inv.items[0])
        inv.items.append(row_class({"item": "SAND", "qty": 6, "unit_price": 55.0}, 2))   # 12 > 10 in stock
        with self.assertRaises(FrappeError):
            inv.check_stock()


# =====================================================================
# 6. Static checks on the DocType files
# =====================================================================
class TestDocTypeFiles(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.docs = {}
        for folder in sorted(os.listdir(DOCTYPE_DIR)):
            path = os.path.join(DOCTYPE_DIR, folder, folder + ".json")
            if os.path.exists(path):
                with open(path, encoding="utf-8") as f:
                    d = json.load(f)
                cls.docs[d["name"]] = (folder, d)

    def test_50_all_new_doctypes_exist_with_controllers(self):
        for name in ("RVTI Purchase Order", "RVTI Purchase Order Item", "RVTI GRN", "RVTI GRN Item",
                     "RVTI Sales Invoice", "RVTI Sales Invoice Item", "RVTI Supplier Contact"):
            self.assertIn(name, self.docs)
            folder, _ = self.docs[name]
            for ext in (".py", ".json", ".js"):
                if ext == ".js" and name.endswith(("Item", "Contact")):
                    continue
                self.assertTrue(os.path.exists(os.path.join(DOCTYPE_DIR, folder, folder + ext)), f"{folder}{ext}")
            expected_class = "class " + name.replace(" ", "")
            with open(os.path.join(DOCTYPE_DIR, folder, folder + ".py"), encoding="utf-8") as f:
                self.assertIn(expected_class, f.read(), f"{folder}.py must define {expected_class[6:]}")

    def test_51_links_and_tables_point_at_real_doctypes(self):
        builtin = {"User"}
        for name, (_, d) in self.docs.items():
            for fld in d["fields"]:
                if fld["fieldtype"] in ("Link", "Table"):
                    target = fld["options"]
                    self.assertTrue(target in self.docs or target in builtin, f"{name}.{fld['fieldname']} -> {target}")

    def test_52_fetch_from_fields_exist(self):
        for name, (_, d) in self.docs.items():
            fields = {f["fieldname"]: f for f in d["fields"]}
            for fld in d["fields"]:
                if "fetch_from" in fld:
                    link, target = fld["fetch_from"].split(".")
                    self.assertIn(link, fields, f"{name}.{fld['fieldname']}")
                    linked = self.docs[fields[link]["options"]][1]
                    self.assertIn(target, [x["fieldname"] for x in linked["fields"]], f"{name}.{fld['fieldname']} fetch_from {fld['fetch_from']}")

    def test_53_no_duplicate_fieldnames_and_naming_series_matches(self):
        for name, (_, d) in self.docs.items():
            names = [f["fieldname"] for f in d["fields"]]
            self.assertEqual(len(names), len(set(names)), name)
            if d.get("autoname") == "naming_series:":
                series = next(f for f in d["fields"] if f["fieldname"] == "naming_series")
                if name in ("RVTI Purchase Order", "RVTI GRN", "RVTI Sales Invoice"):
                    self.assertEqual(series["options"], series["default"], name)

    def test_54_fields_used_by_the_code_exist(self):
        needed = {
            "RVTI Purchase Order": "status supplier items total_qty total_amount submitted_by submitted_on approved_by approved_on rejected_by rejected_on rejection_reason completed_on",
            "RVTI Purchase Order Item": "item qty unit_price amount received_qty",
            "RVTI GRN": "purchase_order supplier warehouse received_on status items has_mismatch mismatch_summary resolution resolution_notes acknowledged_by acknowledged_on stock_updated stock_entry",
            "RVTI GRN Item": "item item_name unit ordered_qty previously_received outstanding_qty received_qty rejected_qty accepted_qty condition discrepancy",
            "RVTI Sales Invoice": "customer warehouse status items total_qty total_amount issued_by issued_on stock_entry cancelled_by cancelled_on cancellation_reason",
            "RVTI Sales Invoice Item": "item qty unit_price amount available_stock",
            "RVTI Stock Entry": "naming_series entry_type posting_date reference_doc items total_qty total_value status remarks supplier customer",
            "RVTI Stock Entry Item": "item qty unit_price total_value to_warehouse from_warehouse",
            "RVTI Item": "current_stock reorder_level status unit_price item_name unit",
        }
        for name, fields in needed.items():
            have = {f["fieldname"] for f in self.docs[name][1]["fields"]}
            for fld in fields.split():
                self.assertIn(fld, have, f"{name} is missing {fld}")

    def test_55_permissions_come_from_the_matrix(self):
        for name in RBAC_MATRIX:
            roles = {p["role"] for p in self.docs[name][1]["permissions"]}
            self.assertEqual(roles, set(RBAC_MATRIX[name]), name)

    def test_56_child_tables_have_no_permissions(self):
        for name, (_, d) in self.docs.items():
            if d.get("istable"):
                self.assertEqual(d["permissions"], [], name)

    def test_57_print_format_is_registered(self):
        path = os.path.join(APP, "inventory_app", "rvti_inventory_app", "print_format", "rvti_sales_invoice", "rvti_sales_invoice.json")
        with open(path, encoding="utf-8") as f:
            d = json.load(f)
        self.assertEqual((d["doc_type"], d["standard"], d["module"]), ("RVTI Sales Invoice", "Yes", "RVTI Inventory App"))

    def test_58_workspace_links_new_doctypes(self):
        path = os.path.join(APP, "inventory_app", "rvti_inventory_app", "workspace", "rvti_inventory", "rvti_inventory.json")
        with open(path, encoding="utf-8") as f:
            d = json.load(f)
        linked = {s["link_to"] for s in d["shortcuts"]}
        for dt in ("RVTI Purchase Order", "RVTI GRN", "RVTI Sales Invoice"):
            self.assertIn(dt, linked)
        labels = {s["label"] for s in d["shortcuts"]}
        blocks = {b["data"]["shortcut_name"] for b in json.loads(d["content"]) if b["type"] == "shortcut"}
        self.assertTrue(blocks <= labels, "a workspace shortcut block has no matching shortcut")


if __name__ == "__main__":
    unittest.main(verbosity=2)

import sys
import os
import json
import types
import unittest

# auth.py imports frappe at the top. Use a small stub if no mock is loaded yet.
if "frappe" not in sys.modules:
    stub = types.ModuleType("frappe")
    stub.whitelist = lambda **kwargs: (lambda f: f)
    sys.modules["frappe"] = stub

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, os.path.join(ROOT, "inventory_app"))

from inventory_app import commercial as c
from inventory_app.auth import RBAC_MATRIX, LOGIN_RETRY_LIMIT, SESSION_TIMEOUT

DOCTYPE_DIR = os.path.join(
    ROOT, "inventory_app", "inventory_app", "rvti_inventory_app", "doctype"
)


def load_doctype(folder):
    with open(os.path.join(DOCTYPE_DIR, folder, folder + ".json"), encoding="utf-8") as f:
        return json.load(f)


def perms_by_role(folder):
    return {p["role"]: p for p in load_doctype(folder)["permissions"]}


class TestPurchaseOrderWorkflow(unittest.TestCase):
    def test_happy_path(self):
        t = c.PO_TRANSITIONS
        self.assertTrue(c.can_transition(t, "Draft", "Pending Approval"))
        self.assertTrue(c.can_transition(t, "Pending Approval", "Issued"))
        self.assertTrue(c.can_transition(t, "Issued", "Completed"))

    def test_cannot_skip_steps(self):
        t = c.PO_TRANSITIONS
        self.assertFalse(c.can_transition(t, "Draft", "Issued"))
        self.assertFalse(c.can_transition(t, "Draft", "Completed"))
        self.assertFalse(c.can_transition(t, "Pending Approval", "Completed"))

    def test_final_states_are_locked(self):
        t = c.PO_TRANSITIONS
        self.assertFalse(c.can_transition(t, "Completed", "Draft"))
        self.assertFalse(c.can_transition(t, "Rejected", "Draft"))
        self.assertFalse(c.can_transition(t, "Rejected", "Issued"))

    def test_rejection_only_from_pending_approval(self):
        t = c.PO_TRANSITIONS
        self.assertTrue(c.can_transition(t, "Pending Approval", "Rejected"))
        self.assertFalse(c.can_transition(t, "Draft", "Rejected"))
        self.assertFalse(c.can_transition(t, "Issued", "Rejected"))

    def test_same_status_is_allowed(self):
        self.assertTrue(c.can_transition(c.PO_TRANSITIONS, "Issued", "Issued"))

    def test_role_check(self):
        self.assertTrue(c.roles_allow(c.PO_STATUS_ROLES, "Issued", ["RVTI Purchasing"]))
        self.assertFalse(c.roles_allow(c.PO_STATUS_ROLES, "Issued", ["RVTI Sales"]))
        self.assertFalse(c.roles_allow(c.PO_STATUS_ROLES, "Issued", ["RVTI Accounting"]))
        self.assertFalse(c.roles_allow(c.PO_STATUS_ROLES, "Issued", ["RVTI Warehousing"]))


class TestPurchaseOrderTotals(unittest.TestCase):
    def test_line_and_total(self):
        self.assertEqual(c.line_amount(10, 25.5), 255.0)
        lines = [{"qty": 10, "rate": 25.5}, {"qty": 3, "rate": 100}]
        self.assertEqual(c.total_amount(lines), 555.0)

    def test_blank_values_count_as_zero(self):
        self.assertEqual(c.line_amount(None, 10), 0.0)
        self.assertEqual(c.total_amount([{"qty": None, "rate": None}]), 0.0)


class TestGrnComparison(unittest.TestCase):
    def test_exact_match_has_no_discrepancy(self):
        r = c.compare_grn_line(100, 0, 100, 0)
        self.assertEqual(r["discrepancy"], "")
        self.assertEqual(r["accepted_qty"], 100)
        self.assertEqual(r["returned_qty"], 0)

    def test_shortage(self):
        r = c.compare_grn_line(100, 0, 80, 0)
        self.assertEqual(r["discrepancy"], "Shortage")
        self.assertEqual(r["accepted_qty"], 80)

    def test_over_delivery_is_capped(self):
        r = c.compare_grn_line(100, 0, 120, 0)
        self.assertEqual(r["discrepancy"], "Over-delivery")
        self.assertEqual(r["accepted_qty"], 100)
        self.assertEqual(r["returned_qty"], 20)

    def test_damaged_goods(self):
        r = c.compare_grn_line(100, 0, 100, 10, "Damaged")
        self.assertEqual(r["discrepancy"], "Damaged")
        self.assertEqual(r["accepted_qty"], 90)
        self.assertEqual(r["returned_qty"], 10)

    def test_rejected_wrong_item(self):
        r = c.compare_grn_line(100, 0, 100, 10, "Wrong Item")
        self.assertEqual(r["discrepancy"], "Rejected")
        self.assertEqual(r["accepted_qty"], 90)

    def test_damaged_and_short(self):
        r = c.compare_grn_line(100, 0, 90, 10, "Damaged")
        self.assertEqual(r["discrepancy"], "Damaged, Shortage")
        self.assertEqual(r["accepted_qty"], 80)

    def test_second_delivery_uses_outstanding(self):
        # 60 came earlier, so 40 is still outstanding
        r = c.compare_grn_line(100, 60, 40, 0)
        self.assertEqual(r["discrepancy"], "")
        self.assertEqual(r["accepted_qty"], 40)

    def test_second_delivery_over(self):
        r = c.compare_grn_line(100, 60, 50, 0)
        self.assertEqual(r["discrepancy"], "Over-delivery")
        self.assertEqual(r["accepted_qty"], 40)
        self.assertEqual(r["returned_qty"], 10)

    def test_summary_flags_only_bad_lines(self):
        lines = [
            {"item": "A", "item_name": "Sand", "discrepancy": ""},
            {"item": "B", "item_name": "Gravel", "discrepancy": "Shortage"},
        ]
        has_issue, text = c.summarize_grn(lines)
        self.assertTrue(has_issue)
        self.assertIn("Gravel: Shortage", text)
        self.assertNotIn("Sand", text)

    def test_summary_clean(self):
        has_issue, text = c.summarize_grn([{"item": "A", "discrepancy": ""}])
        self.assertFalse(has_issue)
        self.assertEqual(text, "")

    def test_po_fully_received(self):
        self.assertTrue(c.po_fully_received([{"qty": 10, "received_qty": 10}]))
        self.assertFalse(c.po_fully_received([{"qty": 10, "received_qty": 9}]))
        self.assertFalse(c.po_fully_received([]))


class TestGrnWorkflow(unittest.TestCase):
    def test_flow(self):
        t = c.GRN_TRANSITIONS
        self.assertTrue(c.can_transition(t, "Draft", "Pending Sign-off"))
        self.assertTrue(c.can_transition(t, "Pending Sign-off", "Acknowledged"))
        self.assertFalse(c.can_transition(t, "Draft", "Acknowledged"))

    def test_only_purchasing_signs_off(self):
        roles = c.GRN_STATUS_ROLES
        self.assertTrue(c.roles_allow(roles, "Acknowledged", ["RVTI Purchasing"]))
        self.assertFalse(c.roles_allow(roles, "Acknowledged", ["RVTI Warehousing"]))

    def test_warehousing_has_no_grn_actions(self):
        for status in c.GRN_STATUS_ROLES:
            self.assertFalse(c.roles_allow(c.GRN_STATUS_ROLES, status, ["RVTI Warehousing"]), status)

    def test_no_reject_status(self):
        # UC-02 only resolves or confirms a mismatch. It has no rejecting step.
        self.assertNotIn("Rejected", c.GRN_TRANSITIONS)
        self.assertEqual(c.GRN_TRANSITIONS["Pending Sign-off"], ["Acknowledged"])

    def test_resolution_options(self):
        self.assertIn("Return to Supplier", c.GRN_RESOLUTIONS)
        self.assertIn("Quarantine Holding", c.GRN_RESOLUTIONS)


class TestInvoiceNumbering(unittest.TestCase):
    def test_matches_rvti_sample(self):
        # sample invoice: No. 25-0026
        self.assertEqual(c.format_document_number(2025, 26), "25-0026")

    def test_first_number_of_the_year(self):
        self.assertEqual(c.format_document_number(2026, 1), "26-0001")

    def test_four_digit_padding(self):
        self.assertEqual(c.format_document_number(2026, 263), "26-0263")

    def test_invoice_doctype_uses_script_naming(self):
        doc = load_doctype("rvti_sales_invoice")
        self.assertEqual(doc.get("naming_rule"), "By script")
        self.assertNotIn("naming_series", {f["fieldname"] for f in doc["fields"]})


class TestStock(unittest.TestCase):
    def test_status(self):
        self.assertEqual(c.stock_status(0, 10), "Out of Stock")
        self.assertEqual(c.stock_status(5, 10), "Low Stock")
        self.assertEqual(c.stock_status(10, 10), "Low Stock")
        self.assertEqual(c.stock_status(11, 10), "In Stock")

    def test_shortage_found(self):
        lines = [{"item": "A", "qty": 10}]
        s = c.find_stock_shortages(lines, {"A": 4})
        self.assertEqual(s, [{"item": "A", "needed": 10.0, "available": 4.0}])

    def test_enough_stock(self):
        self.assertEqual(c.find_stock_shortages([{"item": "A", "qty": 4}], {"A": 4}), [])

    def test_same_item_on_two_lines(self):
        lines = [{"item": "A", "qty": 3}, {"item": "A", "qty": 3}]
        self.assertEqual(len(c.find_stock_shortages(lines, {"A": 5})), 1)

    def test_unknown_item_counts_as_zero(self):
        self.assertEqual(len(c.find_stock_shortages([{"item": "X", "qty": 1}], {})), 1)

    def test_invoice_workflow(self):
        t = c.SI_TRANSITIONS
        self.assertTrue(c.can_transition(t, "Draft", "Issued"))
        self.assertFalse(c.can_transition(t, "Issued", "Draft"))
        self.assertNotIn("Cancelled", t)
        self.assertTrue(c.roles_allow(c.SI_STATUS_ROLES, "Issued", ["RVTI Sales"]))
        self.assertTrue(c.roles_allow(c.SI_STATUS_ROLES, "Issued", ["RVTI Accounting"]))
        self.assertFalse(c.roles_allow(c.SI_STATUS_ROLES, "Issued", ["RVTI Purchasing"]))
        self.assertFalse(c.roles_allow(c.SI_STATUS_ROLES, "Issued", ["RVTI Warehousing"]))


class TestRbacMatrix(unittest.TestCase):
    NEW_DOCTYPES = {
        "rvti_purchase_order": "RVTI Purchase Order",
        "rvti_goods_received_note": "RVTI Goods Received Note",
        "rvti_sales_invoice": "RVTI Sales Invoice",
    }
    OLD_DOCTYPES = {
        "rvti_item": "RVTI Item",
        "rvti_warehouse": "RVTI Warehouse",
        "rvti_stock_entry": "RVTI Stock Entry",
        "rvti_supplier": "RVTI Supplier",
        "rvti_customer": "RVTI Customer",
    }

    def all_doctypes(self):
        d = dict(self.NEW_DOCTYPES)
        d.update(self.OLD_DOCTYPES)
        return d

    def test_json_matches_matrix(self):
        for folder, name in self.all_doctypes().items():
            perms = perms_by_role(folder)
            for role, doctypes in RBAC_MATRIX.items():
                if name in doctypes:
                    self.assertIn(role, perms, f"{name} is missing {role}")
                    given = {k for k, v in perms[role].items() if k != "role" and v == 1}
                    self.assertEqual(given, set(doctypes[name]), f"{name} / {role}")
                else:
                    self.assertNotIn(role, perms, f"{name} should not list {role}")

    def test_admin_and_employee_unchanged(self):
        for folder in self.all_doctypes():
            perms = perms_by_role(folder)
            for key in ("create", "write", "delete", "read"):
                self.assertEqual(perms["RVTI Admin"].get(key), 1, f"{folder} admin {key}")
            self.assertEqual(perms["RVTI Employee"].get("read"), 1)
            for key in ("create", "write", "delete"):
                self.assertEqual(perms["RVTI Employee"].get(key, 0), 0)

    def test_purchasing(self):
        m = RBAC_MATRIX["RVTI Purchasing"]
        for dt in ("RVTI Purchase Order", "RVTI Goods Received Note"):
            self.assertIn("create", m[dt])
            self.assertIn("write", m[dt])
        self.assertIn("read", m["RVTI Item"])
        self.assertIn("create", m["RVTI Item"])
        self.assertNotIn("RVTI Sales Invoice", m)

    def test_warehousing_has_inventory_only(self):
        m = RBAC_MATRIX["RVTI Warehousing"]
        self.assertIn("create", m["RVTI Item"])
        self.assertIn("write", m["RVTI Item"])
        self.assertNotIn("RVTI Goods Received Note", m)
        self.assertNotIn("RVTI Purchase Order", m)
        self.assertNotIn("RVTI Sales Invoice", m)
        # no STT dispatches
        self.assertNotIn("create", m["RVTI Stock Entry"])
        self.assertNotIn("write", m["RVTI Stock Entry"])

    def test_sales_and_accounting_both_issue_invoices(self):
        for role in ("RVTI Sales", "RVTI Accounting"):
            m = RBAC_MATRIX[role]
            self.assertIn("create", m["RVTI Sales Invoice"], role)
            self.assertIn("write", m["RVTI Sales Invoice"], role)
            self.assertIn("print", m["RVTI Sales Invoice"], role)
            self.assertIn("read", m["RVTI Item"], role)

    def test_sales_has_no_purchasing_access(self):
        m = RBAC_MATRIX["RVTI Sales"]
        self.assertNotIn("RVTI Purchase Order", m)
        self.assertNotIn("RVTI Goods Received Note", m)

    def test_accounting_matches_its_use_cases(self):
        # Diagram: Accounting is linked to Generate Sales Invoice (and reports) only
        self.assertEqual(
            set(RBAC_MATRIX["RVTI Accounting"]),
            {"RVTI Sales Invoice", "RVTI Customer", "RVTI Item"},
        )

    def test_each_role_only_touches_its_use_cases(self):
        # Use case diagram links
        po = "RVTI Purchase Order"
        grn = "RVTI Goods Received Note"
        inv = "RVTI Sales Invoice"
        for role in ("RVTI Sales", "RVTI Accounting", "RVTI Warehousing"):
            self.assertNotIn(po, RBAC_MATRIX[role], role)
            self.assertNotIn(grn, RBAC_MATRIX[role], role)
        for role in ("RVTI Purchasing", "RVTI Warehousing"):
            self.assertNotIn(inv, RBAC_MATRIX[role], role)

    def test_accounting_is_not_read_only(self):
        self.assertIn("create", RBAC_MATRIX["RVTI Accounting"]["RVTI Sales Invoice"])

    def test_delete_only_on_inventory_records(self):
        # UC-03: Purchasing and Warehousing add, edit and delete inventory records
        allowed = {("RVTI Purchasing", "RVTI Item"), ("RVTI Warehousing", "RVTI Item")}
        for role, doctypes in RBAC_MATRIX.items():
            for dt, perms in doctypes.items():
                if (role, dt) in allowed:
                    self.assertIn("delete", perms, f"{role} / {dt}")
                else:
                    self.assertNotIn("delete", perms, f"{role} / {dt}")

    def test_inventory_add_edit_delete(self):
        for role in ("RVTI Purchasing", "RVTI Warehousing"):
            perms = RBAC_MATRIX[role]["RVTI Item"]
            for p in ("read", "create", "write", "delete"):
                self.assertIn(p, perms, f"{role} {p}")


class TestLoginRules(unittest.TestCase):
    def test_no_lockout(self):
        # UC-01 4a: invalid login is denied and the user retries. 0 turns off the lockout.
        self.assertEqual(LOGIN_RETRY_LIMIT, 0)

    def test_session_timeout_is_30_minutes(self):
        self.assertEqual(SESSION_TIMEOUT, "00:30:00")


class TestDocTypeDefinitions(unittest.TestCase):
    def test_status_options_match_use_cases(self):
        def status(folder):
            f = next(f for f in load_doctype(folder)["fields"] if f["fieldname"] == "status")
            return f["options"].split("\n")
        self.assertEqual(status("rvti_goods_received_note"), ["Draft", "Pending Sign-off", "Acknowledged"])
        self.assertEqual(status("rvti_sales_invoice"), ["Draft", "Issued"])

    def test_po_status_options(self):
        doc = load_doctype("rvti_purchase_order")
        status = next(f for f in doc["fields"] if f["fieldname"] == "status")
        options = status["options"].split("\n")
        self.assertEqual(options, ["Draft", "Pending Approval", "Issued", "Completed", "Rejected"])
        names = {f["fieldname"] for f in doc["fields"]}
        self.assertIn("rejection_reason", names)

    def test_grn_has_rejected_qty_condition_and_resolution(self):
        item_names = {f["fieldname"] for f in load_doctype("rvti_grn_item")["fields"]}
        self.assertTrue({"rejected_qty", "condition", "accepted_qty", "ordered_qty"} <= item_names)
        grn_names = {f["fieldname"] for f in load_doctype("rvti_goods_received_note")["fields"]}
        self.assertTrue({"resolution", "discrepancy_note", "acknowledged_on", "purchase_order"} <= grn_names)

    def test_supplier_terms_and_contacts(self):
        doc = load_doctype("rvti_supplier")
        terms = next(f for f in doc["fields"] if f["fieldname"] == "payment_terms")
        self.assertIn("COD", terms["options"].split("\n"))
        self.assertIn("Net 30", terms["options"].split("\n"))
        contacts = next(f for f in doc["fields"] if f["fieldname"] == "contacts")
        self.assertEqual(contacts["options"], "RVTI Supplier Contact")

    def test_customer_has_both_addresses(self):
        names = {f["fieldname"] for f in load_doctype("rvti_customer")["fields"]}
        self.assertTrue({"billing_address", "shipping_address"} <= names)

    def test_every_table_points_to_a_child_doctype(self):
        child_names = {}
        for folder in os.listdir(DOCTYPE_DIR):
            path = os.path.join(DOCTYPE_DIR, folder, folder + ".json")
            if os.path.exists(path):
                d = json.load(open(path, encoding="utf-8"))
                child_names[d["name"]] = d.get("istable", 0)
        for folder in os.listdir(DOCTYPE_DIR):
            path = os.path.join(DOCTYPE_DIR, folder, folder + ".json")
            if not os.path.exists(path):
                continue
            for fld in json.load(open(path, encoding="utf-8"))["fields"]:
                if fld["fieldtype"] == "Table":
                    self.assertEqual(child_names.get(fld["options"]), 1, f"{folder}.{fld['fieldname']}")
                if fld["fieldtype"] == "Link" and fld["options"].startswith("RVTI"):
                    self.assertIn(fld["options"], child_names, f"{folder}.{fld['fieldname']}")

    def test_every_doctype_has_controller(self):
        for folder in os.listdir(DOCTYPE_DIR):
            if os.path.exists(os.path.join(DOCTYPE_DIR, folder, folder + ".json")):
                self.assertTrue(os.path.exists(os.path.join(DOCTYPE_DIR, folder, folder + ".py")), folder)
                self.assertTrue(os.path.exists(os.path.join(DOCTYPE_DIR, folder, "__init__.py")), folder)


if __name__ == "__main__":
    unittest.main(verbosity=2)

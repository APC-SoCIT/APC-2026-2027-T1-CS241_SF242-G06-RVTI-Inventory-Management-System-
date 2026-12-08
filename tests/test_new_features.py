import base64
import os
import sys
import types
import unittest
from unittest.mock import MagicMock

# Ensure repo root is on sys.path
REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
APP_PARENT = os.path.join(REPO_ROOT, "inventory_app")
if APP_PARENT not in sys.path:
    sys.path.insert(0, APP_PARENT)

# Provide lightweight frappe stub if running outside Frappe bench
if "frappe" not in sys.modules:
    mock_frappe = MagicMock()
    mock_frappe.whitelist = lambda *a, **kw: (lambda fn: fn)
    mock_frappe._ = lambda s: s
    mock_frappe.conf = {}
    mock_frappe.session = types.SimpleNamespace(user="purchasing@rvti.test", data=types.SimpleNamespace(csrf_token="tok"))
    mock_frappe.PermissionError = PermissionError
    sys.modules["frappe"] = mock_frappe
else:
    mock_frappe = sys.modules["frappe"]

from inventory_app import ai_provider, analytics_service, auth, document_scanner


class TestDocumentScanner(unittest.TestCase):
    def test_scan_incident_report_returns_unapproved_editable_draft(self):
        raw_text = """
        DATE/PETSA: 2026-12-07
        CONTROL NO. IR-26-0099
        A. WHAT/ANONG NANGYARI?
        2 pails of RADMYX leaked during unloading.
        B. WHO/SINO ANG KASANGKOT?
        Miguel Santos
        C. WHEN (DATE & TIME) / KAILAN AT ANONG ORAS NANGYARI?
        12/7/2026 9:30 AM
        D. WHERE / SAAN NANGYARI?
        RVTI Warehouse Bay A
        E. WHY / BAKIT NANGYARI?
        Pallet strap snapped.
        F. HOW / PAANO NANGYARI?
        Isolated pails and logged report.
        PREPARED BY: Miguel Santos
        RECEIVED BY: Paolo Reyes
        """
        res = document_scanner.scan_document_to_draft(
            doc_type="incident_report",
            raw_text=raw_text,
            file_name="ir_scan.txt",
        )
        self.assertEqual(res["status"], "Draft")
        self.assertFalse(res["approved"])
        self.assertTrue(res["auto_filled"])
        self.assertTrue(res["editable"])
        self.assertEqual(res["fields"]["control_no"], "IR-26-0099")
        self.assertIn("RADMYX", res["fields"]["what"])
        self.assertEqual(res["fields"]["prepared_by"], "Miguel Santos")

    def test_scan_base64_text_file_sales_invoice(self):
        txt = "INVOICE NO: 26-0044\nDATE: 2026-12-07\nSOLD TO: WELTANCHAUNG CORPORATION\nTERMS: 30 DAYS\n10 TINS DECKSEAL 4600\n"
        b64 = base64.b64encode(txt.encode("utf-8")).decode("ascii")
        res = document_scanner.scan_document_to_draft(
            doc_type="sales_invoice",
            content_base64=b64,
            file_name="si_upload.txt",
        )
        self.assertEqual(res["status"], "Draft")
        self.assertFalse(res["approved"])
        self.assertEqual(res["fields"]["invoice_no"], "26-0044")
        self.assertEqual(res["fields"]["sold_to_company"], "WELTANCHAUNG CORPORATION")
        self.assertEqual(len(res["fields"]["lines"]), 1)
        self.assertEqual(res["fields"]["lines"][0]["qty"], 10.0)


class TestStrictFourRoleRBAC(unittest.TestCase):
    def test_four_roles_and_tab_visibility(self):
        self.assertEqual(
            auth.RVTI_ALLOWED_ROLES,
            ["Head of Purchasing", "Head of Sales", "Head of Accounting", "Warehousing Officer"],
        )
        orig_get_roles = mock_frappe.get_roles
        try:
            # Head of Purchasing gets full access
            mock_frappe.get_roles = lambda u=None: ["All", "Desk User", "Head of Purchasing"]
            mock_frappe.session.user = "purchasing@rvti.test"
            perm_p = auth.get_my_tab_permissions()
            self.assertTrue(perm_p["full_access"])
            self.assertIn("po", perm_p["allowed_tabs"])
            self.assertIn("users", perm_p["allowed_tabs"])
            self.assertIn("analytics", perm_p["allowed_tabs"])

            # Head of Sales sees only sales-related tabs
            mock_frappe.get_roles = lambda u=None: ["All", "Desk User", "Head of Sales"]
            mock_frappe.session.user = "sales@rvti.test"
            perm_s = auth.get_my_tab_permissions()
            self.assertFalse(perm_s["full_access"])
            self.assertEqual(perm_s["roles"], ["Head of Sales"])
            self.assertIn("invoice", perm_s["allowed_tabs"])
            self.assertNotIn("po", perm_s["allowed_tabs"])
            self.assertNotIn("grn", perm_s["allowed_tabs"])
            self.assertNotIn("users", perm_s["allowed_tabs"])
        finally:
            mock_frappe.get_roles = orig_get_roles


class TestAgnosticLLMAndAgent(unittest.TestCase):
    def test_custom_provider_registration_and_swap(self):
        class CustomEchoProvider(ai_provider.BaseLLMProvider):
            provider_name = "custom_echo"

            def generate(self, prompt, system_prompt=None, temperature=0.2, max_tokens=1024, **kwargs):
                return {"text": f"ECHO:{self.model}:{len(prompt)}", "provider": self.provider_name, "model": self.model or "echo-1", "raw": {}}

        ai_provider.register_llm_provider("custom_echo", CustomEchoProvider)
        llm = ai_provider.get_llm_provider(provider="custom_echo", model="echo-v2")
        out = llm.generate("hello world")
        self.assertEqual(out["provider"], "custom_echo")
        self.assertEqual(out["text"], "ECHO:echo-v2:11")

        providers_info = ai_provider.list_llm_providers()
        self.assertIn("openai", providers_info["registered_providers"])
        self.assertIn("anthropic", providers_info["registered_providers"])
        self.assertIn("gemini", providers_info["registered_providers"])
        self.assertIn("ollama", providers_info["registered_providers"])
        self.assertIn("custom_echo", providers_info["registered_providers"])

    def test_ai_agent_and_recommender_enforce_hitl(self):
        orig_get_all = mock_frappe.get_all
        try:
            mock_frappe.get_all = lambda doctype, **kw: (
                [
                    {"item_code": "AGG-RDX-001", "item_name": "RADMYX", "category": "Aggregates", "unit": "pail",
                     "current_stock": 10, "reorder_level": 25, "standard_cost": 4200, "moving_avg_cost": 4200,
                     "unit_price": 5400, "estimated_selling_cost": 200, "supplier": "SUP-01", "status": "Active"}
                ] if doctype == "RVTI Item" else []
            )
            rec = ai_provider.recommend_restock(horizon_days=30, provider="fallback")
            self.assertEqual(rec["status"], "success")
            self.assertTrue(rec["hitl_enforced"])
            self.assertFalse(rec["auto_approved"])
            self.assertEqual(rec["count"], 1)
            self.assertEqual(rec["recommendations"][0]["hitl_status"], "Pending Human Approval")

            ans = ai_provider.ask_ai_agent("Which items are low on stock?", provider="fallback")
            self.assertEqual(ans["status"], "success")
            self.assertTrue(ans["hitl_enforced"])
            self.assertEqual(ans["context_snapshot"]["reorder_count"], 1)
        finally:
            mock_frappe.get_all = orig_get_all


class TestDrillDownsAndForecasting(unittest.TestCase):
    def test_category_item_drilldown_and_forecast(self):
        orig_get_all = mock_frappe.get_all
        try:
            sample_items = [
                {"item_code": "AGG-RDX-001", "item_name": "RADMYX", "category": "Aggregates", "unit": "pail",
                 "current_stock": 15, "reorder_level": 25, "standard_cost": 4200, "moving_avg_cost": 4200,
                 "unit_price": 5400, "estimated_selling_cost": 200, "supplier": "SUP-01", "status": "Active"},
                {"item_code": "FLD-DCK-001", "item_name": "DECKSEAL", "category": "Fluids", "unit": "tins",
                 "current_stock": 35, "reorder_level": 20, "standard_cost": 4200, "moving_avg_cost": 4200,
                 "unit_price": 4600, "estimated_selling_cost": 180, "supplier": "SUP-02", "status": "Active"},
            ]
            sample_logs = [
                {
                    "name": "LOG-1",
                    "title": "[RVTI Books] Sale | 26-0001",
                    "creation": "2026-12-01 10:00:00",
                    "message": "Date: 2026-12-01 10:00:00\nType: Sale\nReference: 26-0001\nItem: RADMYX (AGG-RDX-001)\nEntity: WELTANCHAUNG CORPORATION\nQty In: 0 | Qty Out: 5 | Balance: 15\nUnit Cost: ₱4,200.00 | Total Value: ₱21,000.00",
                },
                {
                    "name": "LOG-2",
                    "title": "[RVTI Books] Sale | 26-0002",
                    "creation": "2026-12-03 10:00:00",
                    "message": "Date: 2026-12-03 10:00:00\nType: Sale\nReference: 26-0002\nItem: RADMYX (AGG-RDX-001)\nEntity: WELTANCHAUNG CORPORATION\nQty In: 0 | Qty Out: 7 | Balance: 8\nUnit Cost: ₱4,200.00 | Total Value: ₱29,400.00",
                },
            ]
            mock_frappe.get_all = lambda doctype, **kw: sample_items if doctype == "RVTI Item" else sample_logs

            cat_summary = analytics_service.get_drill_down(dimension="category")
            self.assertEqual(cat_summary["status"], "success")
            self.assertEqual(len(cat_summary["rows"]), 2)

            item_drill = analytics_service.get_drill_down(dimension="item", key="AGG-RDX-001")
            self.assertEqual(item_drill["status"], "success")
            self.assertEqual(item_drill["movement_count"], 2)

            fc = analytics_service.get_demand_forecast(item_code="AGG-RDX-001", horizon_days=30, method="exponential_smoothing")
            self.assertEqual(fc["status"], "success")
            self.assertEqual(fc["count"], 1)
            row = fc["forecasts"][0]
            self.assertEqual(row["method_used"], "exponential_smoothing")
            self.assertGreater(row["avg_daily_demand"], 0)
            self.assertTrue(row["hitl_advisory"])

            slow_res = analytics_service.get_slow_non_moving_items(days_threshold=60, slow_daily_threshold=0.25)
            self.assertEqual(slow_res["status"], "success")
            self.assertEqual(slow_res["non_moving_count"], 1)  # FLD-DCK-001 has 0 sales
            self.assertEqual(slow_res["slow_moving_count"], 1)  # AGG-RDX-001 has 12/60 = 0.2/day <= 0.25
            self.assertGreater(slow_res["total_stagnant_carrying_amount"], 0)
        finally:
            mock_frappe.get_all = orig_get_all

    def test_load_all_items_excludes_missing_supplier_column_and_fixes_forecast_bias(self):
        seen_fields = []
        orig_get_all = mock_frappe.get_all
        try:
            sample_items = [
                {"item_code": "AGG-RDX-001", "item_name": "RADMYX", "category": "Aggregates", "unit": "pail",
                 "current_stock": 15, "reorder_level": 25, "standard_cost": 4200, "moving_avg_cost": 4200,
                 "unit_price": 5400, "estimated_selling_cost": 200, "warehouse": "Main Warehouse", "status": "Low Stock"},
            ]
            sample_logs = [
                {"name": "L1", "title": "[RVTI Books] Sale | 26-0001", "creation": "2026-12-01 10:00:00",
                 "message": "Date: 2026-12-01 10:00:00\nType: Sale\nReference: 26-0001\nItem: RADMYX (AGG-RDX-001)\nEntity: CUST-1\nQty In: 0 | Qty Out: 5 | Balance: 15\nUnit Cost: 4200 | Total Value: 21000"},
                {"name": "L2", "title": "[RVTI Books] Sale | 26-0002", "creation": "2026-12-03 10:00:00",
                 "message": "Date: 2026-12-03 10:00:00\nType: Sale\nReference: 26-0002\nItem: RADMYX (AGG-RDX-001)\nEntity: CUST-1\nQty In: 0 | Qty Out: 7 | Balance: 8\nUnit Cost: 4200 | Total Value: 29400"},
            ]
            def fake_get_all(doctype, **kw):
                if doctype == "RVTI Item":
                    seen_fields.extend(kw.get("fields", []))
                    return sample_items
                return sample_logs
            mock_frappe.get_all = fake_get_all
            fc = analytics_service.get_demand_forecast(item_code="AGG-RDX-001", horizon_days=30, method="exponential_smoothing")
            self.assertNotIn("supplier", seen_fields)
            # Zero-sale days are padded, so 12 units across ~8 days cannot inflate to 5.7/day
            self.assertLess(fc["forecasts"][0]["avg_daily_demand"], 2.0)

            bad_method = analytics_service.get_demand_forecast(item_code="AGG-RDX-001", method="unknown_algo")
            self.assertEqual(bad_method["status"], "error")
        finally:
            mock_frappe.get_all = orig_get_all

    def test_scanner_handles_model_numbers_and_rejects_raw_pdf_syntax(self):
        r_line = document_scanner.scan_document_to_draft(
            "sales_invoice",
            raw_text="INVOICE NO: 26-0055\nSOLD TO: ACME\nFLD-BYS-001 B-5715 BOYSEN WALLGUARD 16L 5 4200",
        )
        self.assertEqual(r_line["fields"]["lines"][0]["qty"], 5.0)
        self.assertEqual(r_line["fields"]["lines"][0]["unit_price"], 4200.0)

        fake_pdf = b"%PDF-1.4\n1 0 obj << /Type /Catalog /Pages 2 0 R >> endobj\nstream\n\x00\x01\x02\nendstream\n%%EOF"
        r_pdf = document_scanner.scan_document_to_draft(
            "sales_invoice",
            content_base64=base64.b64encode(fake_pdf).decode("ascii"),
            file_name="scanned.pdf",
        )
        self.assertEqual(r_pdf["status"], "error")

    def test_rbac_enforcement_across_ai_and_analytics(self):
        orig_get_roles = mock_frappe.get_roles
        orig_user = mock_frappe.session.user
        orig_throw = mock_frappe.throw
        def fake_throw(msg, exc=ValueError):
            raise (exc if isinstance(exc, type) and issubclass(exc, BaseException) else ValueError)(msg)
        try:
            mock_frappe.throw = fake_throw
            mock_frappe.session.user = "sales@rvti.test"
            mock_frappe.get_roles = lambda u=None: ["All", "Head of Sales"]
            with self.assertRaises(PermissionError):
                analytics_service.get_demand_forecast()
            with self.assertRaises(PermissionError):
                ai_provider.recommend_restock()
            # Sales CAN scan documents (scanner tab) and run read-only agent query
            res = document_scanner.scan_document_to_draft("sales_invoice", raw_text="INVOICE NO: 26-0001\nSOLD TO: TEST")
            self.assertEqual(res["status"], "Draft")
        finally:
            mock_frappe.get_roles = orig_get_roles
            mock_frappe.session.user = orig_user
            mock_frappe.throw = orig_throw

    def test_error_log_uses_frappe_v15_method_and_error_columns(self):
        seen_log_fields = []
        orig_get_all = mock_frappe.get_all
        try:
            sample_items = [
                {"item_code": "AGG-RDX-001", "item_name": "RADMYX", "category": "Aggregates", "unit": "pail",
                 "current_stock": 5, "reorder_level": 25, "standard_cost": 4200, "moving_avg_cost": 4200,
                 "unit_price": 5400, "estimated_selling_cost": 200, "warehouse": "Main Warehouse", "status": "Low Stock"},
            ]
            sample_v15_logs = [
                {
                    "name": "EL-1",
                    "method": "[RVTI Books] Sale | 26-0010",
                    "error": "Date: 2026-12-01 10:00:00\nType: Sale\nReference: 26-0010\nItem: RADMYX (AGG-RDX-001)\nEntity: CUST-1\nQty In: 0 | Qty Out: 5 | Balance: 5\nUnit Cost: 4200 | Total Value: 21000",
                    "creation": "2026-12-01 10:00:00",
                }
            ]
            def fake_get_all(doctype, **kw):
                if doctype == "RVTI Item":
                    return sample_items
                if doctype == "Error Log":
                    seen_log_fields.extend(kw.get("fields", []))
                    return sample_v15_logs
                return []
            mock_frappe.get_all = fake_get_all
            agent = ai_provider.RVTIAIAgent(provider=ai_provider.RuleBasedFallbackProvider())
            ans = agent.answer_query("which items are at risk")
            self.assertEqual(ans["status"], "success")
            self.assertIn("method", seen_log_fields)
            self.assertIn("error", seen_log_fields)
            self.assertNotIn("title", seen_log_fields)
            self.assertNotIn("message", seen_log_fields)
            self.assertIn("AGG-RDX-001", ans["answer"])
        finally:
            mock_frappe.get_all = orig_get_all


if __name__ == "__main__":
    unittest.main()

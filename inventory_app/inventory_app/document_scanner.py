# Copyright (c) 2026, Reise Verkaufe Traders, Incorporated (RVTI)
# document_scanner.py — Manual Document Upload Scanner & Editable Auto-Fill Drafts
#
# Extracts fields from uploaded PDFs, images, or text documents and returns an
# UNAPPROVED, EDITABLE draft payload (status="Draft", approved=False).
# Uses the model-agnostic LLM provider when configured, with deterministic
# regex/heuristic extraction fallback so scanning works offline too.

import base64
import io
import json
import re
from datetime import datetime

import frappe
from inventory_app.ai_provider import get_llm_provider

SUPPORTED_DOC_TYPES = ("grn", "sales_invoice", "delivery_receipt", "incident_report", "purchase_order")


def _extract_text_from_bytes(raw_bytes, file_name=""):
    """Best-effort text extraction from PDF, image (OCR if available), or plain text."""
    ext = (file_name.rsplit(".", 1)[-1] if "." in (file_name or "") else "").lower()

    if ext == "pdf" or raw_bytes[:4] == b"%PDF":
        for mod_name in ("pypdf", "PyPDF2"):
            try:
                mod = __import__(mod_name)
                reader = mod.PdfReader(io.BytesIO(raw_bytes))
                text = "\n".join(page.extract_text() or "" for page in reader.pages).strip()
                if text:
                    return text, f"{mod_name}_text"
            except Exception:
                pass
        # Avoid feeding raw PDF internal structure (%PDF / obj / endobj / stream) as document text
        ascii_runs = re.findall(rb"[\x20-\x7e]{4,}", raw_bytes)
        pdf_noise = re.compile(r"^(?:%PDF-|%%EOF|\d+\s+\d+\s+obj\b|endobj\b|stream\b|endstream\b|xref\b|trailer\b|startxref\b|<<|>>|/\w+)")
        filtered = [
            r.decode("latin-1", errors="ignore").strip()
            for r in ascii_runs
            if not pdf_noise.match(r.decode("latin-1", errors="ignore").strip())
        ]
        decoded = "\n".join(ln for ln in filtered if ln).strip()
        if decoded:
            return decoded[:12000], "pdf_ascii_fallback"
        return "", "pdf_no_extractable_text"

    if ext in ("png", "jpg", "jpeg", "webp", "bmp", "tiff"):
        try:
            from PIL import Image
            import pytesseract
            img = Image.open(io.BytesIO(raw_bytes))
            text = pytesseract.image_to_string(img).strip()
            if text:
                return text, "tesseract_ocr"
        except Exception:
            pass
        return "", "image_no_ocr_installed"

    return raw_bytes.decode("utf-8", errors="ignore"), "plain_text"


def _find_first(patterns, text, default=""):
    for pat in patterns:
        m = re.search(pat, text, re.IGNORECASE | re.MULTILINE)
        if m:
            return m.group(1).strip()
    return default


def _parse_line_items_heuristic(text):
    """Extract candidate item lines like '10 TINS DECKSEAL 4600' or 'AGG-RDX-001 | 5 | 4200'."""
    items = []
    for line in (text or "").splitlines():
        clean = line.strip()
        if not clean:
            continue
        # Pattern 1: SKU code present (e.g. AGG-RDX-001 ... qty ... price)
        m_sku = re.search(r"\b([A-Z]{2,4}-[A-Z]{2,4}-\d{3})\b", clean)
        if m_sku:
            # Strip SKU, hyphenated model codes (e.g. B-5715, MS-300), and quantity+unit tokens (16L, 20kg)
            remainder = clean.replace(m_sku.group(1), "")
            remainder = re.sub(r"\b[A-Z]{1,4}-\d{2,6}\b", "", remainder, flags=re.IGNORECASE)
            remainder = re.sub(r"\b\d+(?:\.\d+)?(?:kg|kgs|l|liters?|ml|psi|mm|cm|m)\b", "", remainder, flags=re.IGNORECASE)
            nums = re.findall(r"\b\d+(?:,\d{3})*(?:\.\d{1,2})?\b", remainder)
            qty = float(nums[-2].replace(",", "")) if len(nums) >= 2 else (float(nums[0].replace(",", "")) if len(nums) == 1 else 1.0)
            price = float(nums[-1].replace(",", "")) if len(nums) >= 2 else 0.0
            items.append({
                "code": m_sku.group(1),
                "description": clean,
                "qty": qty,
                "unit_price": price,
            })
            continue
        # Pattern 2: "<qty> <uom> <description> <price>"
        m_row = re.match(r"^(\d+(?:\.\d+)?)\s+([A-Za-z/]{2,10})\s+(.+?)\s+(\d+(?:,\d{3})*(?:\.\d{1,2})?)$", clean)
        if m_row:
            items.append({
                "code": "",
                "qty": float(m_row.group(1)),
                "uom": m_row.group(2).upper(),
                "description": m_row.group(3).strip(),
                "unit_price": float(m_row.group(4).replace(",", "")),
            })
    return items


def _heuristic_extract(doc_type, text):
    """Deterministic field extraction per RVTI document template."""
    today_str = datetime.now().strftime("%Y-%m-%d")
    lines = _parse_line_items_heuristic(text)

    if doc_type == "grn":
        return {
            "po_number": _find_first([r"P\.?O\.?\s*(?:NO\.?|#)\s*[:\-]?\s*([A-Z0-9\-]+)"], text),
            "grn_number": _find_first([r"GRN\s*(?:NO\.?|#)\s*[:\-]?\s*([A-Z0-9\-]+)"], text),
            "supplier": _find_first([r"SUPPLIER\s*[:\-]\s*(.+)"], text),
            "delivery_date": _find_first([r"(?:DELIVERY\s+)?DATE\s*[:\-]\s*(\d{4}-\d{2}-\d{2}|\d{1,2}/\d{1,2}/\d{2,4})"], text, today_str),
            "si_number": _find_first([r"S\.?I\.?\s*(?:NO\.?|#)\s*[:\-]?\s*([A-Z0-9\-/]+)"], text, "N/A"),
            "dr_number": _find_first([r"D\.?R\.?\s*(?:NO\.?|#)\s*[:\-]?\s*([A-Z0-9\-/]+)"], text, "N/A"),
            "remarks": _find_first([r"REMARKS?\s*[:\-]\s*(.+)"], text),
            "lines": lines,
        }

    if doc_type == "sales_invoice":
        return {
            "invoice_no": _find_first([r"(?:INVOICE|S\.?I\.?)\s*(?:NO\.?|#)\s*[:\-]?\s*([A-Z0-9\-]+)"], text),
            "date": _find_first([r"DATE\s*[:\-]\s*(\d{4}-\d{2}-\d{2}|\d{1,2}/\d{1,2}/\d{2,4})"], text, today_str),
            "sold_to_company": _find_first([r"SOLD\s+TO\s*[:\-]?\s*(.+)"], text),
            "sold_to_address": _find_first([r"ADDRESS\s*[:\-]\s*(.+)"], text),
            "po_no": _find_first([r"P\.?O\.?\s*(?:NO\.?|#)\s*[:\-]?\s*([A-Z0-9\-]+)"], text),
            "dr_no": _find_first([r"D\.?R\.?\s*(?:NO\.?|#)\s*[:\-]?\s*([A-Z0-9\-]+)"], text),
            "terms": _find_first([r"TERMS?\s*[:\-]\s*(.+)"], text, "30 DAYS"),
            "sales_person": _find_first([r"SALES\s*PERSON\s*[:\-]\s*(.+)"], text),
            "lines": lines,
        }

    if doc_type == "delivery_receipt":
        return {
            "dr_no": _find_first([r"(?:D\.?R\.?|DELIVERY\s+RECEIPT)\s*(?:NO\.?|#)\s*[:\-]?\s*([A-Z0-9\-]+)"], text),
            "date": _find_first([r"DATE\s*[:\-]\s*(\d{4}-\d{2}-\d{2}|\d{1,2}/\d{1,2}/\d{2,4})"], text, today_str),
            "client_name": _find_first([r"(?:CLIENT(?:'S)?\s+NAME|DELIVERED\s+TO)\s*[:\-]?\s*(.+)"], text),
            "project": _find_first([r"PROJECT(?:\s+NAME)?\s*[:\-]\s*(.+)"], text),
            "address": _find_first([r"ADDRESS\s*[:\-]\s*(.+)"], text),
            "term": _find_first([r"TERMS?\s*[:\-]\s*(.+)"], text),
            "po_no": _find_first([r"P\.?O\.?\s*(?:NO\.?|#)\s*[:\-]?\s*([A-Z0-9\-]+)"], text),
            "lines": lines,
        }

    if doc_type == "incident_report":
        return {
            "control_no": _find_first([r"CONTROL\s*NO\.?\s*[:\-]?\s*([A-Z0-9\-]+)"], text),
            "date": _find_first([r"DATE(?:/PETSA)?\s*[:\-]\s*(\d{4}-\d{2}-\d{2}|\d{1,2}/\d{1,2}/\d{2,4})"], text, today_str),
            "what": _find_first([r"A\.\s*WHAT[^\n]*\n+([^\n]+)", r"WHAT\s*[:\-]\s*(.+)"], text),
            "who": _find_first([r"B\.\s*WHO[^\n]*\n+([^\n]+)", r"WHO\s*[:\-]\s*(.+)"], text),
            "when": _find_first([r"C\.\s*WHEN[^\n]*\n+([^\n]+)", r"WHEN\s*[:\-]\s*(.+)"], text),
            "where": _find_first([r"D\.\s*WHERE[^\n]*\n+([^\n]+)", r"WHERE\s*[:\-]\s*(.+)"], text),
            "why": _find_first([r"E\.\s*WHY[^\n]*\n+([^\n]+)", r"WHY\s*[:\-]\s*(.+)"], text),
            "how": _find_first([r"F\.\s*HOW[^\n]*\n+([^\n]+)", r"HOW\s*[:\-]\s*(.+)"], text),
            "prepared_by": _find_first([r"PREPARED\s+BY\s*[:\-]\s*(.+)"], text),
            "received_by": _find_first([r"RECEIVED\s+BY\s*[:\-]\s*(.+)"], text),
        }

    # purchase_order
    return {
        "po_no": _find_first([r"P\.?O\.?\s*(?:NO\.?|#)\s*[:\-]?\s*([A-Z0-9\-]+)"], text),
        "supplier": _find_first([r"SUPPLIER\s*[:\-]\s*(.+)"], text),
        "date": _find_first([r"DATE\s*[:\-]\s*(\d{4}-\d{2}-\d{2}|\d{1,2}/\d{1,2}/\d{2,4})"], text, today_str),
        "lines": lines,
    }


@frappe.whitelist()
def scan_document_to_draft(
    doc_type,
    raw_text="",
    content_base64="",
    file_name="",
    provider=None,
    model=None,
):
    """
    Scan a manually uploaded document (PDF, image, or text) and return an
    UNAPPROVED, EDITABLE draft payload for human review and editing.
    Never writes or approves any record automatically.
    """
    from inventory_app.auth import require_tab_access
    require_tab_access("scanner", message="You do not have permission to scan documents.")
    doc_type = str(doc_type or "").strip().lower()
    if doc_type not in SUPPORTED_DOC_TYPES:
        return {
            "status": "error",
            "message": f"Unsupported doc_type '{doc_type}'. Must be one of: {', '.join(SUPPORTED_DOC_TYPES)}",
        }

    extracted_text = str(raw_text or "").strip()
    extraction_method = "raw_text"

    if not extracted_text and content_base64:
        try:
            b64_clean = content_base64.split(",", 1)[-1]
            raw_bytes = base64.b64decode(b64_clean)
            extracted_text, extraction_method = _extract_text_from_bytes(raw_bytes, file_name=file_name)
        except Exception as exc:
            return {"status": "error", "message": f"Failed to decode uploaded file: {exc}"}

    if not extracted_text:
        return {
            "status": "error",
            "message": "No readable text could be extracted from the uploaded document. Paste text or upload a text-searchable PDF/document.",
            "extraction_method": extraction_method,
        }

    fields = _heuristic_extract(doc_type, extracted_text)
    llm = get_llm_provider(provider=provider, model=model)
    llm_used = False

    if llm.provider_name != "fallback":
        prompt = (
            f"Extract structured fields for an RVTI '{doc_type}' document from the text below.\n"
            f"Return JSON matching these keys: {json.dumps(list(fields.keys()))}.\n"
            f"Document Text:\n{extracted_text[:8000]}"
        )
        try:
            llm_res = llm.generate_json(prompt, system_prompt="Extract document fields accurately into JSON. Do not invent missing values.")
            if isinstance(llm_res.get("json"), dict) and "raw_text" not in llm_res["json"]:
                for k, v in llm_res["json"].items():
                    if v not in (None, "", []):
                        fields[k] = v
                llm_used = True
        except Exception:
            pass

    return {
        "status": "Draft",
        "approved": False,
        "auto_filled": True,
        "editable": True,
        "doc_type": doc_type,
        "file_name": file_name or "",
        "extraction_method": extraction_method,
        "llm_provider": llm.provider_name if llm_used else "heuristic",
        "extracted_text_preview": extracted_text[:600],
        "fields": fields,
        "message": "Document scanned into an editable draft. Review and edit fields before saving or approving.",
    }

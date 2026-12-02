import frappe
from frappe.model.naming import getseries

from inventory_app.commercial import format_document_number


def next_document_number(key, date=None):
    """Next number for one document type, counted per year (example 26-0001).

    Each key has its own counter, so invoices, POs and GRNs do not share numbers.
    """
    year = frappe.utils.getdate(date).year
    series = f"RVTI-{key}-{year % 100:02d}-"
    count = int(getseries(series, 4))
    return format_document_number(year, count)

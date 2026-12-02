# ERD update: commercial workflows (Member 2)

The PNG/PDF ERDs in this folder were not changed. This file lists what to add to them.

## New and changed tables

| Table (DocType) | Key fields | Links to |
|---|---|---|
| **customers** (`RVTI Customer`) *new in ERD* | customer_name (PK), contact_person, email, phone, billing_address, shipping_address | referenced by sales_invoices |
| **suppliers** (`RVTI Supplier`) | supplier_name (PK), payment_terms, tax_id, address | supplier_contacts, purchase_orders |
| **supplier_contacts** *new* | contact_name, designation, email, phone, is_primary | suppliers |
| **purchase_orders** | name (PK), supplier, order_date, expected_delivery, status (Draft / Pending Approval / Issued / Completed / Rejected), total_amount, submitted_by/on, approved_by/on, rejected_by/on, rejection_reason | suppliers |
| **purchase_order_items** | purchase_order, item, qty, unit_price, amount, received_qty | purchase_orders, items |
| **grns** (`RVTI GRN`) | name (PK), purchase_order, supplier, warehouse, received_on, delivery_note_no, status (Draft / Pending Acknowledgment / Acknowledged / Cancelled), has_mismatch, mismatch_summary, resolution, resolution_notes, acknowledged_by/on, stock_entry | purchase_orders, warehouses, stock_entries |
| **grn_items** | grn, item, ordered_qty, previously_received, outstanding_qty, received_qty, **rejected_qty**, accepted_qty, **condition** (Good / Damaged), discrepancy | grns, items |
| **sales_invoices** | name (PK, series RVTI-SI-YYYY-####), **customer** *(new link)*, posting_date, due_date, warehouse, status (Draft / Issued / Cancelled), total_amount, issued_by/on, cancelled_by/on, stock_entry | customers, stock_entries |
| **sales_invoice_items** | sales_invoice, item, qty, unit_price, amount | sales_invoices, items |

## Diagram

```mermaid
erDiagram
    SUPPLIER ||--o{ SUPPLIER_CONTACT : has
    SUPPLIER ||--o{ PURCHASE_ORDER : receives
    PURCHASE_ORDER ||--|{ PURCHASE_ORDER_ITEM : contains
    ITEM ||--o{ PURCHASE_ORDER_ITEM : ordered_as
    PURCHASE_ORDER ||--o{ GRN : delivered_by
    GRN ||--|{ GRN_ITEM : contains
    ITEM ||--o{ GRN_ITEM : received_as
    WAREHOUSE ||--o{ GRN : stores
    CUSTOMER ||--o{ SALES_INVOICE : billed_in
    SALES_INVOICE ||--|{ SALES_INVOICE_ITEM : contains
    ITEM ||--o{ SALES_INVOICE_ITEM : sold_as
    GRN ||--o| STOCK_ENTRY : logs_receipt
    SALES_INVOICE ||--o| STOCK_ENTRY : logs_dispatch
```

The ERD's rejected quantity and condition fields on the GRN line carry the shortage, over-delivery and damage handling: the system compares received against outstanding quantity and sets the mismatch flag that the Head of Purchasing resolves before sign-off.

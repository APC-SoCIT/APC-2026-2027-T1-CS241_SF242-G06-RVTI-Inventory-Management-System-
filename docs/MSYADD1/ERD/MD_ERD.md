# RVTI Inventory Management System
## Entity Relationship Diagram (ERD) — Updated & Defended

> **Diagram Version:** Post-Defense Refinements (Current)  
> **Format:** Crow's Foot Entity Relationship Diagram (PlantUML `.puml` & Mermaid compatible)  
> **Location:** `docs/MSYADD1/ERD/New Erd.png`  
> **Previous Versions:** `docs/MSYADD1/ERD/2ndOldERD.png`, `docs/MSYADD1/ERD/OLD_ERD.pdf`

---

## What Changed in the Updated ERD (Key Refinements)

Based on defense panel recommendations and schema consistency reviews:

1. **Goods Received Note Standardization (`goods_received_notes` & `grn_number`):**
   - Replaced legacy "goods_receipts" naming with standard industrial terminology: **`goods_received_notes`** and child table **`goods_received_note_items`**.
   - Primary key is **`grn_id`** and official document reference is **`grn_number`** (Goods Received Note Number), deprecating generic receipt identifiers.

2. **Fixed Procurement Line-Item Linkage (`items` ➔ `purchase_order_items` ➔ `purchase_orders`):**
   - Corrected previous diagram defect where `purchase_orders` was accidentally disconnected from line items.
   - Restored authentic relational structure:
     - `purchase_orders` (1) ─── **contains** ───< (M) `purchase_order_items`
     - `items` (1) ─── **ordered as** ───< (M) `purchase_order_items`
   - This directly models the requirement **"items -----> Purchase"** where items are ordered through purchase order line items belonging to purchase orders.

3. **Complete Three-Way Document & Line-Item Symmetry:**
   - **Procurement:** `purchase_orders` (1) ───< `purchase_order_items` (M) >─── (1) `items`
   - **Receiving:** `goods_received_notes` (1) ───< `goods_received_note_items` (M) >─── (1) `items`
   - **Sales:** `sales_invoices` (1) ───< `sale_items` (M) >─── (1) `items`
   - **Linking PO to GRN:** `purchase_orders` (1) ─── **received through** ───< (0..M) `goods_received_notes`

4. **Preserved Customer & Supplier Relationships:**
   - `customers` places `sales_invoices`.
   - `suppliers` supplies `purchase_orders` and acts as `preferred_supplier` for `items`.

---

## Rendered Entity Relationship Diagram

**Rendered Image:** [`New Erd.png`](New%20Erd.png)

![RVTI ERD](New%20Erd.png)

---

## PlantUML ERD Source Code (draw.io compatible)

You can copy and paste this directly into **draw.io** (*Arrange ➔ Insert ➔ Advanced ➔ PlantUML...*) or preview in VS Code:

```plantuml
@startuml New_ERD
skinparam linetype ortho
skinparam roundcorner 5
skinparam defaultFontName Arial
skinparam defaultFontSize 11
skinparam shadowing false

skinparam class {
  BackgroundColor White
  ArrowColor #1E293B
  BorderColor #334155
  FontSize 11
}

' ==============================================================
' TOP ROW: Governance, Parties, and Catalogs
' ==============================================================
entity "roles" as roles #FEE2E2 {
  * **role_id** : INT <<PK>>
  --
  role_name : VARCHAR(50)
  description : TEXT
}

entity "users" as users #FEE2E2 {
  * **user_id** : INT <<PK>>
  --
  username : VARCHAR(50)
  full_name : VARCHAR(100)
  email : VARCHAR(100)
  password_hash : VARCHAR(255)
  role_id : INT <<FK>>
  is_active : TINYINT(1)
  created_at : DATETIME
}

entity "suppliers" as suppliers #DCFCE7 {
  * **supplier_id** : INT <<PK>>
  --
  supplier_name : VARCHAR(100)
  contact_person : VARCHAR(100)
  phone : VARCHAR(30)
  email : VARCHAR(100)
  address : VARCHAR(255)
}

entity "categories" as categories #EDE9FE {
  * **category_id** : INT <<PK>>
  --
  category_name : VARCHAR(100)
  description : TEXT
}

entity "customers" as customers #E0F2FE {
  * **customer_id** : INT <<PK>>
  --
  customer_name : VARCHAR(100)
  contact_person : VARCHAR(100)
  phone : VARCHAR(30)
  email : VARCHAR(100)
  address : VARCHAR(255)
}

' ==============================================================
' MIDDLE ROW: Central Entities & Core Documents
' ==============================================================
entity "purchase_orders" as purchase_orders #DCFCE7 {
  * **po_id** : INT <<PK>>
  --
  po_number : VARCHAR(50)
  supplier_id : INT <<FK>>
  created_by : INT <<FK>>
  order_date : DATETIME
  status : VARCHAR(20)
  total_amount : DECIMAL(10,2)
}

entity "items" as items #FEE2E2 {
  * **item_id** : INT <<PK>>
  --
  item_code : VARCHAR(50)
  item_name : VARCHAR(100)
  category_id : INT <<FK>>
  preferred_supplier_id : INT <<FK>>
  cost_price : DECIMAL(10,2)
  selling_price : DECIMAL(10,2)
  current_stock : INT
  reorder_level : INT
}

entity "sales_invoices" as sales_invoices #DCFCE7 {
  * **sale_id** : INT <<PK>>
  --
  invoice_number : VARCHAR(50)
  customer_id : INT <<FK>>
  created_by : INT <<FK>>
  sale_date : DATETIME
  total_amount : DECIMAL(10,2)
  status : VARCHAR(20)
}

entity "ai_recommendations" as ai_recommendations #E0F2FE {
  * **recommendation_id** : INT <<PK>>
  --
  recommendation_type : VARCHAR(50)
  item_id : INT <<FK>>
  suggested_qty : INT
  reason : TEXT
  status : VARCHAR(20)
  reviewed_by : INT <<FK>>
  reviewed_at : DATETIME
  created_at : DATETIME
}

' ==============================================================
' BOTTOM ROW: Goods Receiving & Line-Item Tables
' ==============================================================
entity "goods_received_notes" as goods_received_notes #DCFCE7 {
  * **grn_id** : INT <<PK>>
  --
  grn_number : VARCHAR(50)
  po_id : INT <<FK>>
  received_by : INT <<FK>>
  received_date : DATETIME
  delivery_status : VARCHAR(20)
  has_discrepancy : TINYINT(1)
  discrepancy_remarks : TEXT
}

entity "purchase_order_items" as purchase_order_items #EDE9FE {
  * **po_item_id** : INT <<PK>>
  --
  po_id : INT <<FK>>
  item_id : INT <<FK>>
  quantity : INT
  unit_cost : DECIMAL(10,2)
  total_cost : DECIMAL(10,2)
}

entity "goods_received_note_items" as goods_received_note_items #EDE9FE {
  * **grn_item_id** : INT <<PK>>
  --
  grn_id : INT <<FK>>
  item_id : INT <<FK>>
  quantity_received : INT
  quantity_rejected : INT
  condition_status : VARCHAR(30)
  remarks : TEXT
}

entity "sale_items" as sale_items #EDE9FE {
  * **sale_item_id** : INT <<PK>>
  --
  sale_id : INT <<FK>>
  item_id : INT <<FK>>
  quantity : INT
  unit_price : DECIMAL(10,2)
  total_price : DECIMAL(10,2)
}

' ==============================================================
' RELATIONSHIPS & CARDINALITIES
' ==============================================================
roles ||--o{ users : "has"
users ||--o{ purchase_orders : "creates"
users ||--o{ goods_received_notes : "acknowledges"
users ||--o{ sales_invoices : "creates"
users ||--o{ ai_recommendations : "reviews"

categories ||--o{ items : "contains"
suppliers ||--o{ items : "preferred_supplier"
suppliers ||--o{ purchase_orders : "supplies"

purchase_orders ||--|{ purchase_order_items : "contains"
items ||--o{ purchase_order_items : "ordered as"

purchase_orders ||--o{ goods_received_notes : "received through"
goods_received_notes ||--|{ goods_received_note_items : "contains"
items ||--o{ goods_received_note_items : "received as"

customers ||--o{ sales_invoices : "places"
sales_invoices ||--|{ sale_items : "contains"
items ||--o{ sale_items : "sold as"

items ||--o{ ai_recommendations : "for"

@enduml
```

---

## Mermaid ERD Format

```mermaid
erDiagram
    roles ||--o{ users : "has"
    users ||--o{ purchase_orders : "creates"
    users ||--o{ goods_received_notes : "acknowledges"
    users ||--o{ sales_invoices : "creates"
    users ||--o{ ai_recommendations : "reviews"

    categories ||--o{ items : "contains"
    suppliers ||--o{ items : "preferred_supplier"
    suppliers ||--o{ purchase_orders : "supplies"

    purchase_orders ||--|{ purchase_order_items : "contains"
    items ||--o{ purchase_order_items : "ordered as"

    purchase_orders ||--o{ goods_received_notes : "received through"
    goods_received_notes ||--|{ goods_received_note_items : "contains"
    items ||--o{ goods_received_note_items : "received as"

    customers ||--o{ sales_invoices : "places"
    sales_invoices ||--|{ sale_items : "contains"
    items ||--o{ sale_items : "sold as"

    items ||--o{ ai_recommendations : "for"

    roles {
        int role_id PK
        string role_name
        string description
    }

    users {
        int user_id PK
        string username
        string full_name
        string email
        string password_hash
        int role_id FK
        boolean is_active
        datetime created_at
    }

    items {
        int item_id PK
        string item_code
        string item_name
        int category_id FK
        int preferred_supplier_id FK
        decimal cost_price
        decimal selling_price
        int current_stock
        int reorder_level
    }

    purchase_orders {
        int po_id PK
        string po_number
        int supplier_id FK
        int created_by FK
        datetime order_date
        string status
        decimal total_amount
    }

    purchase_order_items {
        int po_item_id PK
        int po_id FK
        int item_id FK
        int quantity
        decimal unit_cost
        decimal total_cost
    }

    goods_received_notes {
        int grn_id PK
        string grn_number
        int po_id FK
        int received_by FK
        datetime received_date
        string delivery_status
        boolean has_discrepancy
        string discrepancy_remarks
    }

    goods_received_note_items {
        int grn_item_id PK
        int grn_id FK
        int item_id FK
        int quantity_received
        int quantity_rejected
        string condition_status
        string remarks
    }

    sales_invoices {
        int sale_id PK
        string invoice_number
        int customer_id FK
        int created_by FK
        datetime sale_date
        decimal total_amount
        string status
    }

    sale_items {
        int sale_item_id PK
        int sale_id FK
        int item_id FK
        int quantity
        decimal unit_price
        decimal total_price
    }
```

---

## Data Dictionary & Cardinality Matrix

| Parent Table | Relationship | Child Table | Foreign Key | Cardinality | Business Meaning |
|:---|:---|:---|:---|:---|:---|
| `roles` | has | `users` | `users.role_id` | $1 : N$ | Every user is assigned an RBAC role |
| `users` | creates | `purchase_orders` | `purchase_orders.created_by` | $1 : N$ | Head of Purchasing creates POs |
| `users` | acknowledges | `goods_received_notes` | `goods_received_notes.received_by` | $1 : N$ | Warehousing Officer inspects & acknowledges GRNs |
| `users` | creates | `sales_invoices` | `sales_invoices.created_by` | $1 : N$ | Head of Sales creates customer invoices |
| `users` | reviews | `ai_recommendations` | `ai_recommendations.reviewed_by` | $1 : N$ | Staff reviews Human-in-the-Loop AI suggestions |
| `suppliers` | supplies | `purchase_orders` | `purchase_orders.supplier_id` | $1 : N$ | POs are placed with registered suppliers |
| `suppliers` | preferred_supplier | `items` | `items.preferred_supplier_id` | $1 : N$ | Default replenishment vendor for an item |
| `categories` | contains | `items` | `items.category_id` | $1 : N$ | Items belong to a product category |
| `purchase_orders` | contains | `purchase_order_items` | `purchase_order_items.po_id` | $1 : M$ | Line items on a purchase order |
| `items` | ordered as | `purchase_order_items` | `purchase_order_items.item_id` | $1 : N$ | Items referenced on procurement lines |
| `purchase_orders` | received through | `goods_received_notes` | `goods_received_notes.po_id` | $1 : 0..N$ | POs are fulfilled via one or more GRNs |
| `goods_received_notes` | contains | `goods_received_note_items` | `goods_received_note_items.grn_id` | $1 : M$ | Line items received at warehouse dock |
| `items` | received as | `goods_received_note_items` | `goods_received_note_items.item_id` | $1 : N$ | Items received and checked for discrepancies |
| `customers` | places | `sales_invoices` | `sales_invoices.customer_id` | $1 : N$ | Invoices are issued to registered customers |
| `sales_invoices` | contains | `sale_items` | `sale_items.sale_id` | $1 : M$ | Line items on a sales invoice |
| `items` | sold as | `sale_items` | `sale_items.item_id` | $1 : N$ | Items sold and deducted from warehouse inventory |
| `items` | for | `ai_recommendations` | `ai_recommendations.item_id` | $1 : N$ | AI models monitor stock velocity for items |

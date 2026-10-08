# C4 Architecture Diagrams – RVTI Inventory Management System (v5)

> **Diagram Version:** v5 (Current)  
> **Framework:** C4 Model by Simon Brown (Context, Containers, Components, **Code**)  
> **Format:** **PlantUML (`.puml`)** — directly compatible with draw.io, VS Code PlantUML, and GitHub Markdown  
> **Traceability:** Aligned with Current Swimlane Diagrams (01–06) & Latest Code Commits

---

## What Changed in Version 5 (Key Architectural Refinements)

1. **Level 4 is Officially CODE:**
   - In strict accordance with Simon Brown's C4 model specification, **Level 4 represents Code** (Class Diagram / Document Object Model), zooming directly into custom Frappe DocTypes (`RVTIStockEntry`, `RVTIStockEntryItem`, `RVTIItem`, `RVTISupplier`, `RVTICustomer`, `RVTIWarehouse`), authentication controllers (`auth.py`), and the AI service connector (`AIAssistantConnector`).
   - Organized into **4 intuitive clusters** (The Building Block, Master Cards, Activity Records, and System Helpers) so that anyone can immediately grasp how the system functions.

2. **Full PlantUML (`.puml`) Standardization:**
   - All diagrams are written in clean **PlantUML** format. You can copy/paste any diagram block directly into **draw.io** (*Arrange → Insert → Advanced → PlantUML...*) to view or visually edit!

3. **Alignment with 6 Redefined Swimlane Workflows:**
   - **01. Manage Users:** System Administrator manages user provisioning, credentials, and RBAC via `auth.py`.
   - **02. Acknowledge GRN:** Warehousing Officer physically receives shipments, reconciles against POs, and creates/acknowledges Goods Receipt Notes (`RVTIStockEntry` with entry_type `"Material Receipt"`).
   - **03. Manage Inventory:** Head of Purchasing and Warehousing configure Item master catalog (`RVTIItem`), assign warehouses (`RVTIWarehouse`), and set reorder thresholds.
   - **04. Create Purchase Order:** Head of Purchasing drafts POs, verifies automated AI duplicate PO detection flags, and dispatches PO emails to Suppliers (`RVTISupplier`).
   - **05. Generate Sales Invoice:** Head of Sales verifies real-time stock availability, processes customer orders (`RVTICustomer`), and issues Sales Invoices.
   - **06. Manage Reports:** Head of Accounting generates inventory valuation compliant with **PAS 2 (Lower of Cost and Net Realizable Value)** and monitors slow/non-moving stock.

---

## Level 1 — System Context Diagram
**PlantUML File:** [`c4v5_level1.puml`](c4v5_level1.puml)

The System Context diagram establishes the operational boundary of the RVTI system, mapping all internal human stakeholders and external entities communicating with the core platform.

```plantuml
@startuml c4v5_level1
!include <C4/C4_Context>

LAYOUT_WITH_LEGEND()

title System Context Diagram - RVTI Inventory Management System (v5)

Person(purchasing, "Head of Purchasing", "Manages inventory, creates POs, reviews AI purchasing suggestions.")
Person(warehouse, "Warehousing Officer", "Receives dock shipments, acknowledges GRNs, tracks stock movement.")
Person(sales, "Head of Sales", "Checks stock availability, generates Sales Invoices, coordinates orders.")
Person(accounting, "Head of Accounting", "Reviews valuation reports, audits movements, ensures PAS 2 compliance.")
Person(admin, "System Administrator", "Manages user accounts, assigns roles, and configures system RBAC.")

System(ims, "RVTI Inventory Management System", "Frappe v15 / custom app with dynamic role dashboard, automated GRN & Sales Invoicing, duplicate PO detection, PAS 2 inventory valuation, and HITL AI assistant.")

System_Ext(supplier, "Supplier", "Fulfills purchase orders and delivers stock with shipping documents.")
System_Ext(customer, "Customer", "Receives sales invoices and goods fulfillment from RVTI sales orders.")

Rel(purchasing, ims, "Creates POs, reviews AI alerts, updates prices", "HTTPS / Browser")
Rel(warehouse, ims, "Acknowledges GRNs, tracks stock movement", "HTTPS / Browser")
Rel(sales, ims, "Views stock availability, generates Sales Invoices", "HTTPS / Browser")
Rel(accounting, ims, "Accesses PAS 2 valuation & compliance reports", "HTTPS / Browser")
Rel(admin, ims, "Manages accounts & assigns role permissions", "HTTPS / Browser")

Rel(ims, supplier, "Sends Purchase Orders", "Email / PDF")
Rel(ims, customer, "Issues Sales Invoices", "Email / PDF")

@enduml
```

---

## Level 2 — Container Diagram
**PlantUML File:** [`c4v5_level2.puml`](c4v5_level2.puml)

The Container diagram reveals the high-level deployable units inside the system boundary, their runtime environments, and inter-service communication protocols.

```plantuml
@startuml c4v5_level2
!include <C4/C4_Container>

LAYOUT_WITH_LEGEND()

title Container Diagram - RVTI Inventory Management System (v5)

Person_Ext(users, "RVTI Internal Users", "Purchasing, Warehouse, Sales, Accounting, System Admin accessing system via browser.")

System_Boundary(c1, "RVTI Inventory Management System (Docker / Cloud)") {
    Container(web, "Web Application", "Frappe Framework v15 / Python / JS", "Serves dynamic role dashboard, sidebar navigation, custom DocTypes (Item, Stock Entry, PO), auth endpoints, and business logic. Port 8000.")
    Container(ai, "AI Service", "Python FastAPI Microservice", "Analyzes stock trends, detects duplicate POs, identifies slow-moving items, and generates HITL purchasing suggestions. Port 8001.")
    ContainerDb(redis, "Redis Cache & Queue", "Redis 7", "Caches authenticated user sessions, CSRF tokens, and queues background jobs. Port 6379.")
    Container(worker, "Background Worker", "Frappe Worker Process", "Consumes asynchronous tasks: scheduled PAS 2 reports, email dispatches, periodic stock audit calculations.")
    ContainerDb(db, "Database", "MariaDB 10.6", "Stores users, roles, RVTIItems, Stock Entries, Suppliers, Customers, audit logs, and reports (utf8mb4). Port 3306.")
}

System_Ext(supplier, "Supplier", "External vendor receiving purchase orders.")
System_Ext(customer, "Customer", "External client receiving sales invoices.")

Rel(users, web, "Interacts with role dashboard", "HTTPS / Port 8000")
Rel(web, db, "Reads & writes persistent DocTypes", "SQL / Port 3306")
Rel(web, ai, "Requests duplicate check & suggestions", "REST / HTTP: 8001")
Rel(web, redis, "Caches sessions, enqueues jobs", "TCP / Port 6379")
Rel(redis, worker, "Dispatches queued background tasks", "TCP / Port 6379")
Rel(worker, db, "Persists report outputs & status", "SQL / Port 3306")
Rel(ai, db, "Queries historical item records", "SQL / Read-only")

Rel(web, supplier, "Sends approved Purchase Orders", "Email / SMTP")
Rel(web, customer, "Sends Sales Invoices", "Email / SMTP")

@enduml
```

---

## Level 3 — Component Diagram
**PlantUML File:** [`c4v5_level3.puml`](c4v5_level3.puml)

The Component diagram inspects the Web Application container, detailing its internal software modules, UI routing layers, and how each user role maps to specific operational components.

```plantuml
@startuml c4v5_level3
!include <C4/C4_Component>

LAYOUT_WITH_LEGEND()

title Component Diagram - Inside Web Application Container (v5)

Person(admin, "System Admin", "Manages user accounts & roles")
Person(purchasing, "Head of Purchasing", "Manages purchasing & inventory")
Person(warehouse, "Warehousing Officer", "Receives shipments & tracks stock")
Person(sales, "Head of Sales", "Generates sales invoices")
Person(accounting, "Head of Accounting", "Reviews valuation & compliance")

Container_Boundary(web, "Web Application Container (Frappe Framework / inventory_app)") {
    Component(ui_shell, "Dynamic Role Dashboard & Sidebar Shell", "role_manager.html, app.js, ui.js", "Collapsible sidebar drawer, view switcher, dynamic role switcher, and responsive UI shell.")
    Component(auth_mod, "User & Access Control Module", "auth.py / Frappe Auth / CSRF", "Handles registration, login/logout hooks, user retrieval, and role assignments.")
    Component(inv_mod, "Inventory & Warehouse Module", "RVTIItem, RVTIWarehouse, views-inventory.js", "Item master, standard rates, stock thresholds, and warehouse bin availability tracking.")
    Component(proc_mod, "Procurement & PO Module", "RVTISupplier, views-orders.js", "PO drafting, supplier assignment, duplicate PO pre-validation, and submission workflow.")
    Component(grn_mod, "Receiving & GRN Module", "RVTIStockEntry (Receipt), Stock Ledger", "Goods receipt verification against PO, discrepancy checking, and GRN acknowledgment.")
    Component(sales_mod, "Sales Invoicing Module", "RVTICustomer, views-sales-reports.js", "Sales invoice generation, customer order matching, and real-time stock deduction verification.")
    Component(rep_mod, "Stock Analysis & Reporting Module", "Frappe Reports, PAS 2 Engine", "PAS 2 valuation (Lower of Cost and NRV), slow/non-moving stock alerts, and audit logs.")
    Component(ai_conn, "AI Assistant Connector (HITL)", "Python REST Client / Adapter", "Bridge to AI Service; dispatches stock data and receives recommendations for human review.")
}

ContainerDb(db, "MariaDB Database", "MariaDB 10.6", "Stores users, inventory, POs, GRNs, and reports.")
Container(ai_svc, "AI Service Container", "Python FastAPI", "AI analysis, duplicate PO matching, and stock predictions.")

Rel(admin, ui_shell, "Logs in / manages roles")
Rel(purchasing, ui_shell, "Navigates Purchasing & Inventory")
Rel(warehouse, ui_shell, "Navigates Dock Receiving & Stock")
Rel(sales, ui_shell, "Navigates Sales Invoicing")
Rel(accounting, ui_shell, "Navigates PAS 2 Reports")

Rel(ui_shell, auth_mod, "Invokes auth endpoints")
Rel(ui_shell, inv_mod, "Switches to Inventory View")
Rel(ui_shell, proc_mod, "Switches to Orders View")
Rel(ui_shell, grn_mod, "Switches to GRN View")
Rel(ui_shell, sales_mod, "Switches to Sales View")
Rel(ui_shell, rep_mod, "Switches to Reports View")

Rel(proc_mod, ai_conn, "Requests duplicate check")
Rel(inv_mod, ai_conn, "Requests reorder suggestions")

Rel(auth_mod, db, "Validates sessions & roles", "SQL")
Rel(inv_mod, db, "Reads/writes RVTIItem", "SQL")
Rel(proc_mod, db, "Stores PO records", "SQL")
Rel(grn_mod, db, "Commits RVTIStockEntry", "SQL")
Rel(sales_mod, db, "Updates stock & orders", "SQL")
Rel(rep_mod, db, "Queries stock ledger", "SQL")

Rel(ai_conn, ai_svc, "Sends stock/PO payloads", "REST / HTTP")

@enduml
```

---

## Level 4 — Code Diagram (Class & Document Object Model)
**PlantUML File:** [`c4v5_level4.puml`](c4v5_level4.puml)

Level 4 fulfills the authentic 4th "C" of Simon Brown's C4 model by providing the **UML Class Diagram and Document Object Model** implemented in Python and Frappe Framework.

### 🧒 Plain-English Explanation (The "Store Analogy")
1. **🏛️ The Building Block (`frappe.model.document.Document`):** The master rulebook. Every record gets automatic ID codes, timestamps, and safety rules (`validate()` to catch mistakes, and `on_submit()` to lock receipts so no one can tamper with them).
2. **📦 The Master Cards (What We Keep Track Of):**
   * **Product Card (`RVTIItem`):** Remembers item codes, costs, and selling prices. Warns when stock is low (`check_reorder_level()`) and calculates PAS 2 accounting value (`calculate_pas2_valuation()`).
   * **Supplier Profile (`RVTISupplier`):** Who we buy goods from.
   * **Customer Profile (`RVTICustomer`):** Who buys goods from us.
   * **Warehouse Room (`RVTIWarehouse`):** Which room and shelf holds our stock.
3. **📋 The Activity Records (When Goods Move In or Out):**
   * **Stock Movement Slip (`RVTIStockEntry`):** The official receipt created whenever shipments arrive at the dock (GRN), items are sold, or goods move between shelves.
   * **Slip Row Items (`RVTIStockEntryItem`):** Itemized rows on the receipt (*e.g. 50 bearings at ₱120 each = ₱6,000*).
4. **🛡️ The System Helpers (Security & Smart Intelligence):**
   * **Security Gatekeeper (`auth.py`):** Checks logins and manages user roles.
   * **AI Smart Assistant (`AIAssistantConnector`):** Friendly robot co-pilot that catches duplicate purchase orders and recommends when to restock.

```plantuml
@startuml c4v5_level4
skinparam classAttributeIconSize 0
skinparam roundCorner 10
skinparam shadowing false
skinparam defaultFontName "Arial"
skinparam package {
    BorderColor #2B6CB0
    FontColor #1A365D
    FontStyle bold
}
skinparam class {
    BackgroundColor White
    ArrowColor #2B6CB0
    BorderColor #2B6CB0
    HeaderBackgroundColor #2B6CB0
    FontColor #1A365D
}

title Level 4: Code Architecture - Core Inventory, Procurement & Auth (v5)

package "1. The Building Block (Framework Base)" #EBF8FF {
    abstract class "frappe.model.document.Document" as Document #E8F1FC {
        + name : str (Unique ID)
        + docstatus : int (0=Draft, 1=Submitted, 2=Cancelled)
        + owner : str
        + creation : datetime
        + modified : datetime
        --
        + validate() : void [Checks for mistakes]
        + before_save() : void
        + on_submit() : void [Locks record with digital seal]
        + on_cancel() : void
    }
}

package "2. The Master Cards (The Things We Track)" #E6FFFA {
    class "RVTIItem" as Item #FFFFFF {
        + item_code : str [Primary Key]
        + item_name : str
        + standard_rate : float [Selling Price]
        + valuation_rate : float [Cost Price]
        + net_realizable_value : float [NRV]
        + reorder_level : float [Low Stock Alert Level]
        + reorder_qty : float
        + is_slow_moving : bool
        --
        + check_reorder_level(current_qty) : bool
        + calculate_pas2_valuation() : float [Lower of Cost & NRV]
        + get_active_stock(warehouse) : float
    }

    class "RVTISupplier" as Supplier #FFFFFF {
        + supplier_name : str
        + email_id : str
        + contact_no : str
        + payment_terms : str
        --
        + get_pending_pos() : list
    }

    class "RVTICustomer" as Customer #FFFFFF {
        + customer_name : str
        + email_id : str
        + contact_no : str
        --
        + get_sales_history() : list
    }

    class "RVTIWarehouse" as Warehouse #FFFFFF {
        + warehouse_name : str
        + location : str
        --
        + get_bin_balance(item_code) : float
    }
}

package "3. The Activity Records (When Goods Move In or Out)" #FFFAF0 {
    class "RVTIStockEntry" as StockEntry #FFFFFF {
        + entry_type : str ["Material Receipt", "Issue", "Transfer"]
        + posting_date : date
        + posting_time : time
        + supplier : str [Link to RVTISupplier]
        + customer : str [Link to RVTICustomer]
        + purchase_order : str
        + total_qty : float
        + total_amount : float
        + is_grn_acknowledged : bool [Checked by Warehouse Officer]
        + duplicate_po_flag : bool
        --
        + validate() : void
        + on_submit() : void
        + acknowledge_grn(officer) : void
        + detect_duplicate_po() : bool
        + post_to_stock_ledger() : void
    }

    class "RVTIStockEntryItem" as StockEntryItem #FFFFFF {
        + item_code : str [Link to RVTIItem]
        + item_name : str
        + qty : float [How many pieces]
        + basic_rate : float [Price per piece]
        + amount : float [qty * rate]
        + s_warehouse : str [Source Room]
        + t_warehouse : str [Target Room]
        --
        + calculate_amount() : float
        + validate_warehouse() : void
    }
}

package "4. The System Helpers (Security & Smart Intelligence)" #FAF5FF {
    class "RVTIAuthManager (auth.py)" as AuthManager #FFFBEB {
        --
        + on_login(login_manager) : void
        + on_logout() : void
        + register_user(full_name, email, password, role) : dict
        + get_rvti_users() : list
        + update_user_role(user_email, new_role) : dict
        + verify_csrf_token(token) : bool
    }

    class "AIAssistantConnector" as AIAssistant #F3E8FF {
        + base_url : str = "http://ai-service:8001"
        + timeout : int = 10
        --
        + detect_duplicate_po(po_payload) : dict
        + get_reorder_recommendations(stock_levels) : list
        + evaluate_slow_moving_stock(history_data) : dict
    }
}

' Inheritance
Document <|-- Item
Document <|-- Supplier
Document <|-- Customer
Document <|-- Warehouse
Document <|-- StockEntry
Document <|-- StockEntryItem

' Composition & Associations
StockEntry "1" *-- "1..*" StockEntryItem : contains item rows >
StockEntryItem ..> Item : says which product >
StockEntryItem ..> Warehouse : targets room >
StockEntry ..> Supplier : linked vendor >
StockEntry ..> Customer : linked client >

' Helpers
StockEntry ..> AIAssistant : asks "Is this duplicate?" >
Item ..> AIAssistant : provides velocity data >
AuthManager ..> Document : manages User & Role >

@enduml
```

---

## Actor–Module & Swimlane Traceability Matrix

| Swimlane ID & Process | Primary Actor | C4 Level 3 Component | C4 Level 4 Code Entities |
|:---|:---|:---|:---|
| **01. Manage Users** | System Administrator | User & Access Control Module | `RVTIAuthManager`, `User`, `Role` |
| **02. Acknowledge GRN** | Warehousing Officer | Receiving & GRN Module | `RVTIStockEntry`, `RVTIStockEntryItem`, `RVTIWarehouse` |
| **03. Manage Inventory** | Head of Purchasing / Warehousing | Inventory & Warehouse Module | `RVTIItem`, `RVTIWarehouse` |
| **04. Create Purchase Order** | Head of Purchasing | Procurement & PO Module + AI Connector | `RVTIStockEntry`, `RVTISupplier`, `AIAssistantConnector` |
| **05. Generate Sales Invoice** | Head of Sales | Sales Invoicing Module | `RVTIStockEntry`, `RVTICustomer`, `RVTIItem` |
| **06. Manage Reports** | Head of Accounting | Stock Analysis & Reporting Module | `RVTIItem` (`calculate_pas2_valuation`), Stock Ledger |

---

## How to Edit in draw.io

1. Open **[draw.io](https://app.diagrams.net)**.
2. In the top menu, click **Arrange → Insert → Advanced → PlantUML...**  
   *(or click the **`+`** icon on the toolbar → **Advanced** → **PlantUML...**)*.
3. Copy the code block from any of the `.puml` files above and paste it.
4. Click **Insert** — draw.io will instantly lay out all shapes, connectors, and text for visual editing!

---

## Summary of File Artifacts in this Folder

| File | Type | Description |
|:---|:---|:---|
| [`c4v5_level1.puml`](c4v5_level1.puml) | PlantUML | Level 1: System Context Diagram Source |
| [`c4v5_level2.puml`](c4v5_level2.puml) | PlantUML | Level 2: Container Diagram Source |
| [`c4v5_level3.puml`](c4v5_level3.puml) | PlantUML | Level 3: Component Diagram Source |
| [`c4v5_level4.puml`](c4v5_level4.puml) | PlantUML | Level 4: Code Diagram Source (Class & Document Model) |

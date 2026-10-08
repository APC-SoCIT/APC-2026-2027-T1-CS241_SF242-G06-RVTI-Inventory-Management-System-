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

Level 4 fulfills the authentic 4th "C" of Simon Brown's C4 model by zooming into **one specific component from Level 3** — the **AI Assistant Connector (HITL)** — to reveal the concrete software classes, controllers, and microservice execution flow that implement it.

### 🧒 Plain-English Explanation (Execution Flow)
1. **User Action (Event Trigger):** When an employee drafts a purchase order in the Web App, the `POValidationHook` controller intercepts the form submission.
2. **Analysis Engine:** The `AIAssistantConnector` receives the order. It uses the `DuplicatePODetector` to calculate similarity against recent orders and `ReorderAdvisor` to check sales velocity.
3. **Microservice Call:** The `AIServiceClient` sends a fast HTTP POST request to the Python FastAPI microservice (`ai-service:8001`).
4. **Human-in-the-Loop Review:** The AI response is parsed into a `RecommendationResult` card on screen. If a duplicate order is detected or reorders are advised, the human buyer can review and either **Approve** or **Reject** the recommendation.

```plantuml
@startuml c4v5_level4
skinparam classAttributeIconSize 0
skinparam roundCorner 10
skinparam shadowing false
skinparam defaultFontName "Arial"
skinparam rankdir TB
skinparam nodesep 50
skinparam ranksep 40

skinparam class {
    BackgroundColor White
    ArrowColor #2B6CB0
    BorderColor #2B6CB0
    HeaderBackgroundColor #2B6CB0
    FontColor #1A365D
}

title Level 4: Code Diagram - Inside the AI Assistant Connector (HITL)

package "1. Event Trigger (Web Application)" #EBF8FF {
    class "POValidationHook" as Hook <<controller>> {
        + on_validate(doc) : void
        + on_submit(doc) : void
    }
}

package "2. Decision & Analysis Engine" #E6FFFA {
    class "AIAssistantConnector" as Connector <<service>> {
        - client : AIServiceClient
        - detector : DuplicatePODetector
        - advisor : ReorderAdvisor
        --
        + evaluate_purchase_order(po_data) : RecommendationResult
        + get_stock_restock_plan(stock_data) : list
    }

    class "DuplicatePODetector" as DuplicateDetector <<service>> {
        - similarity_threshold : float = 0.85
        - lookback_days : int = 14
        --
        + check_duplicate(vendor, items) : bool
        + calculate_similarity_score() : float
    }

    class "ReorderAdvisor" as ReorderAdvisor <<service>> {
        --
        + analyze_velocity(sales_history) : float
        + calculate_suggested_qty() : int
    }
}

package "3. External Microservice Bridge" #FAF5FF {
    class "AIServiceClient" as APIClient <<client>> {
        - base_url : str = "http://ai-service:8001"
        - timeout : int = 5
        --
        + post_detect_duplicate(payload) : dict
        + post_predict_demand(payload) : dict
    }
}

package "4. Human-in-the-Loop (HITL) Decision Card" #FFFAF0 {
    class "RecommendationResult" as Result <<data>> {
        + is_duplicate : bool
        + duplicate_warning_message : str
        + suggested_reorder_qty : int
        + confidence_score : float
        --
        + require_human_review() : bool
        + apply_decision(approved: bool) : void
    }
}

' Execution Flow
Hook --> Connector : 1. User drafts PO -> triggers AI check
Connector *-- DuplicateDetector : uses
Connector *-- ReorderAdvisor : uses
Connector --> APIClient : 2. Calls Python AI microservice
APIClient ..> Result : 3. Parses AI JSON response
Connector --> Result : 4. Displays recommendation to human user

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

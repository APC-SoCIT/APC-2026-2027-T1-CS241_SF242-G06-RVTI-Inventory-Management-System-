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
**PlantUML File:** [`c4v5_level1.puml`](c4v5_level1.puml) | **Rendered Image:** [`c4v5_level1.png`](c4v5_level1.png)

![Level 1 — System Context Diagram](c4v5_level1.png)

The System Context diagram establishes the operational boundary of the RVTI system, mapping all internal human stakeholders and external entities communicating with the core platform.

```plantuml
@startuml c4v5_level1
!include <C4/C4_Context>

LAYOUT_WITH_LEGEND()

title System Context Diagram - RVTI Inventory Management System

Person(purchasing, "Head of Purchasing", "Oversees procurement workflows, purchase orders, goods receiving reconciliation, user management, and operational reports.")
Person(warehouse, "Warehousing Officer", "Manages warehouse stock levels, inventory movements, user management, and stock reports.")
Person(sales, "Head of Sales", "Processes sales transactions, generates customer sales invoices, manages user accounts, and views sales reports.")
Person(accounting, "Head of Accounting", "Reviews and audits sales invoices, manages user accounts, and inspects inventory valuation reports.")

System(ims, "RVTI Inventory Management System", "Centralized inventory management platform supporting inventory, procurement, goods receiving, sales invoicing, reporting, and Human-in-the-Loop AI advisory functions.")

System_Ext(ai, "AI Assistant", "Supporting advisory service that flags inventory for reorder or duplicate review, suggests purchase order quantities, and compiles report analytics.")

' Concise interactions without technical protocols or UC codes
Rel(purchasing, ims, "Manages procurement and inventory")
Rel(warehouse, ims, "Manages inventory and goods receiving")
Rel(sales, ims, "Processes sales and invoices")
Rel(accounting, ims, "Reviews sales and reporting information")

Rel(ai, ims, "Provides advisory recommendations and analytics")

@enduml
```

---

## Level 2 — Container Diagram
**PlantUML File:** [`c4v5_level2.puml`](c4v5_level2.puml) | **Rendered Image:** [`c4v5_level2.png`](c4v5_level2.png)

![Level 2 — Container Diagram](c4v5_level2.png)

The Container diagram reveals the high-level deployable units inside the system boundary, their runtime environments, and inter-service communication protocols.

```plantuml
@startuml c4v5_level2
!include <C4/C4_Container>

LAYOUT_WITH_LEGEND()

title Container Diagram - RVTI Inventory Management System

Person(purchasing, "Head of Purchasing", "Oversees procurement workflows, purchase orders, goods receiving reconciliation, user management, and operational reports.")
Person(warehouse, "Warehousing Officer", "Manages warehouse stock levels, inventory movements, user management, and stock reports.")
Person(sales, "Head of Sales", "Processes sales transactions, generates customer sales invoices, manages user accounts, and views sales reports.")
Person(accounting, "Head of Accounting", "Reviews and audits sales invoices, manages user accounts, and inspects inventory valuation reports.")

System_Boundary(c1, "RVTI Inventory Management System") {
    Container(web, "Web Application", "Frappe Framework v15 / Python / JS", "Delivers dynamic role dashboard, inventory and procurement workflows, and REST endpoints. Port 8000.")
    Container(ai, "AI Assistant Service", "Python FastAPI", "Advisory microservice providing duplicate PO detection, restock forecasting, and report anomaly analytics. Port 8001.")
    ContainerDb(redis, "Cache & Task Queue", "Redis 7", "Caches user sessions and queues background reporting and processing jobs. Port 6379.")
    Container(worker, "Background Worker", "Frappe Worker Process", "Consumes asynchronous background jobs: scheduled report generation and notifications.")
    ContainerDb(db, "Relational Database", "MariaDB 10.6", "Centralized persistence storing inventory items, stock transactions, purchase orders, invoices, users, and audit logs. Port 3306.")
}

' Human Actor Connections
Rel(purchasing, web, "Manages procurement and inventory", "HTTPS: 8000")
Rel(warehouse, web, "Manages inventory and goods receiving", "HTTPS: 8000")
Rel(sales, web, "Processes sales and invoices", "HTTPS: 8000")
Rel(accounting, web, "Reviews sales and reporting information", "HTTPS: 8000")

' Container Inter-Service Connections
Rel(web, db, "Reads and writes records", "SQL: 3306")
Rel(web, ai, "Requests advisory recommendations", "REST: 8001")
Rel(web, redis, "Caches sessions and enqueues jobs", "TCP: 6379")
Rel(redis, worker, "Dispatches background tasks", "TCP: 6379")
Rel(worker, db, "Stores compiled reports", "SQL: 3306")
Rel(ai, db, "Reads historical data (Read-only)", "SQL: 3306")

@enduml
```

---

## Level 3 — Component Diagram
**PlantUML File:** [`c4v5_level3.puml`](c4v5_level3.puml) | **Rendered Image:** [`c4v5_level3.png`](c4v5_level3.png)

![Level 3 — Component Diagram](c4v5_level3.png)

The Component diagram inspects the Web Application container, detailing its internal software modules, UI routing layers, and how each user role maps to specific operational components.

```plantuml
@startuml c4v5_level3
!include <C4/C4_Component>

LAYOUT_WITH_LEGEND()

title Component Diagram - Web Application Container

' 4 Approved Internal Actors
Person(purchasing, "Head of Purchasing", "Oversees procurement workflows, purchase orders, goods receiving reconciliation, user management, and operational reports.")
Person(warehouse, "Warehousing Officer", "Manages warehouse stock levels, inventory movements, user management, and stock reports.")
Person(sales, "Head of Sales", "Processes sales transactions, generates customer sales invoices, manages user accounts, and views sales reports.")
Person(accounting, "Head of Accounting", "Reviews and audits sales invoices, manages user accounts, and inspects inventory valuation reports.")

Container_Boundary(web, "Web Application Container (Frappe Framework / inventory_app)") {
    Component(ui_shell, "Dynamic Role Dashboard & Sidebar Shell", "role_manager.html, app.js", "Collapsible navigation drawer and role-based view switcher.")

    Component(auth_mod, "Authentication & Session Module", "auth.py / Frappe Auth", "Handles user login, logout, session lifetime, and role-based access control.")
    Component(grn_mod, "Goods Receipt Note (GRN) Module", "RVTIStockEntry (Receipt)", "Verifies delivered shipments against POs, records timestamps, and flags discrepancies.")
    Component(inv_mod, "Inventory Management Module", "RVTIItem, RVTIWarehouse", "Manages tire item catalog, stock levels, warehouse transfers, and adjustments.")
    Component(po_mod, "Procurement & Purchase Order Module", "RVTISupplier, views-orders.js", "Creates purchase orders, evaluates restock triggers, and manages supplier terms.")
    Component(sales_mod, "Sales Invoicing Module", "RVTICustomer, views-sales-reports.js", "Processes customer orders, validates available stock, and generates sales invoices.")
    Component(report_mod, "Reporting & PAS 2 Valuation Module", "Frappe Reports, PAS 2 Engine", "Computes inventory valuation (FIFO/Weighted Avg), audit logs, and exports PDF/Excel.")

    Component(ai_conn, "AI Advisory Connector (HITL)", "Python REST Client", "Human-in-the-Loop gateway requesting restock suggestions and duplicate PO warnings.")
}

' External Backends
ContainerDb(db, "MariaDB Database", "MariaDB 10.6", "Centralized relational persistence for inventory records, orders, invoices, and audit logs.")
Container(ai_svc, "AI Service Container", "Python FastAPI", "Advisory machine learning microservice for duplicate PO matching and restock analytics.")

' Actor to UI Gateway
Rel(purchasing, ui_shell, "Manages procurement views")
Rel(warehouse, ui_shell, "Manages warehouse views")
Rel(sales, ui_shell, "Manages sales views")
Rel(accounting, ui_shell, "Manages audit & report views")

' UI Gateway routes to Functional Modules
Rel(ui_shell, auth_mod, "Loads")
Rel(ui_shell, grn_mod, "Loads")
Rel(ui_shell, inv_mod, "Loads")
Rel(ui_shell, po_mod, "Loads")
Rel(ui_shell, sales_mod, "Loads")
Rel(ui_shell, report_mod, "Loads")

' Inter-Module Dependencies
Rel(inv_mod, grn_mod, "Updates stock from receipts")
Rel(po_mod, inv_mod, "Triggers PO on low stock threshold")

' Advisory AI Support (Human-in-the-Loop)
Rel(inv_mod, ai_conn, "Queries stock insights")
Rel(po_mod, ai_conn, "Checks duplicate POs & reorder advice")
Rel(report_mod, ai_conn, "Requests trend analytics")
Rel(ai_conn, ai_svc, "REST / HTTP: 8001")

' Centralized Database Persistence
Rel(auth_mod, db, "SQL")
Rel(grn_mod, db, "SQL")
Rel(inv_mod, db, "SQL")
Rel(po_mod, db, "SQL")
Rel(sales_mod, db, "SQL")
Rel(report_mod, db, "SQL")

@enduml
```

---

## Level 4 — Code Diagram (Class Architecture & Human-in-the-Loop Governance)
**PlantUML File:** [`c4v5_level4.puml`](c4v5_level4.puml) | **Rendered Image:** [`c4v5_level4.png`](c4v5_level4.png)

![Level 4 — Code Diagram](c4v5_level4.png)

Level 4 fulfills the authentic 4th "C" of Simon Brown's C4 model by zooming into **the AI Assistant / Human-in-the-Loop component from Level 3** to reveal the concrete software classes, attributes, methods, and governance flow that enforce human approval before any transaction applies.

### 🧒 Plain-English Explanation (Human-in-the-Loop Governance Flow)
1. **User Request Initiation:** A human officer (Purchasing, Warehousing, Sales, or Accounting) triggers an inventory check, purchase order, or report compilation via `HumanReviewController`.
2. **Advisory Evaluation:** `AIRecommendationService` analyzes the transaction using domain advisors (`ReorderAdvisor`, `DuplicateReviewAnalyzer`, `ReportAnalyticsAdvisor`).
3. **Advisory Result Generation:** An immutable `RecommendationResult` card is produced, containing the recommendation flag, explanation, suggested quantities, and approval state.
4. **Mandatory Human Verification:** The recommendation is delivered to `HumanReviewController`. The officer reviews the explanation and records a decision (**Approved** or **Rejected**).
5. **Governed Business Execution:** The system executes `ApprovedBusinessTransaction` **only** if explicit human approval was granted; the AI can never finalize transactions autonomously.

```plantuml
@startuml c4v5_level4
skinparam classAttributeIconSize 0
skinparam roundCorner 10
skinparam shadowing false
skinparam defaultFontName "Arial"
skinparam rankdir TB
skinparam nodesep 45
skinparam ranksep 35

skinparam class {
    BackgroundColor White
    ArrowColor #2B6CB0
    BorderColor #2B6CB0
    HeaderBackgroundColor #2B6CB0
    FontColor #1A365D
}

title C4 Level 4: Code Diagram - Human-in-the-Loop (HITL) AI Recommendation Architecture

package "1. User Governance and Controller Layer" #EBF8FF {
    class "HumanReviewController" as Controller <<controller>> {
        - current_user_role : String
        - active_transaction_id : String
        --
        + initiate_request(transaction_data) : void
        + display_recommendation(result: RecommendationResult) : void
        + submit_human_decision(approved: Boolean) : void
        + apply_approved_action() : void
    }
}

package "2. AI Advisory Service Layer" #E6FFFA {
    class "AIRecommendationService" as Service <<service>> {
        - reorder_advisor : ReorderAdvisor
        - duplicate_analyzer : DuplicateReviewAnalyzer
        - report_analyzer : ReportAnalyticsAdvisor
        --
        + evaluate_inventory_status(item_data) : RecommendationResult
        + evaluate_purchase_order(po_data) : RecommendationResult
        + compile_report_analytics(report_data) : RecommendationResult
    }

    class "ReorderAdvisor" as ReorderAdvisor <<analyzer>> {
        --
        + evaluate_reorder_threshold(stock_level, threshold) : Boolean
        + generate_suggested_quantity(usage_data) : Integer
    }

    class "DuplicateReviewAnalyzer" as DuplicateAnalyzer <<analyzer>> {
        --
        + check_duplicate_orders(vendor, item_list) : Boolean
        + flag_duplicate_records(data) : String
    }

    class "ReportAnalyticsAdvisor" as ReportAdvisor <<analyzer>> {
        --
        + compile_trend_analytics(report_data) : String
        + flag_items_for_attention(stock_records) : List
    }
}

package "3. Advisory Result and Decision State" #FFFAF0 {
    class "RecommendationResult" as Result <<data>> {
        + recommendation_type : String
        + reason_explanation : String
        + suggested_quantity : Integer
        + review_status : String
        + human_reviewer : String
        --
        + requires_human_approval() : Boolean
        + record_human_decision(approved: Boolean, reviewer: String) : void
        + is_actionable() : Boolean
    }
}

package "4. Executed Business Action" #F0FFF4 {
    class "ApprovedBusinessTransaction" as Action <<action>> {
        + transaction_id : String
        + execution_timestamp : DateTime
        --
        + finalize_purchase_order() : void
        + update_inventory_thresholds() : void
        + publish_report_summary() : void
    }
}

' Execution Flow: Human-in-the-Loop Governance
Controller --> Service : 1. Dispatches transaction data for advisory evaluation
Service *-- ReorderAdvisor : uses
Service *-- DuplicateAnalyzer : uses
Service *-- ReportAdvisor : uses
Service --> Result : 2. Generates advisory recommendation (flag / suggestion)
Result ..> Controller : 3. Delivered for human verification
Controller ..> Result : 4. Records human decision (approval/rejection)
Controller --> Action : 5. Applies transaction ONLY upon human confirmation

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

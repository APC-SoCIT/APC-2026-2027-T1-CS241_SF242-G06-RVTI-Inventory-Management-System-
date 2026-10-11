# C4 Architecture Diagrams – RVTI Inventory Management System (v5)

> **Diagram Version:** v5 (Current)  
> **Framework:** C4 Model by Simon Brown (Context, Containers, Components, **Code**)  
> **Format:** **PlantUML (`.puml`)** — directly compatible with draw.io, VS Code PlantUML, and GitHub Markdown  
> **Traceability:** Aligned with Current Swimlane Diagrams (01–06) & Latest Code Commits

---

## What Changed in Version 5 (Key Architectural Refinements)

1. **Level 4 is Harmonized (C4-Deployment Standard):**
   - Standardized using `!include <C4/C4_Deployment>` to ensure **100% visual and syntactic harmony** across all four levels (Context, Container, Component, Deployment).
   - Maps the physical and containerized deployment topology: Client Workstations, Ubuntu Linux Host, Docker Compose environment, internal container network, and port mappings (`8000`, `8001`, `6379`, `3306`).
   - Completely avoids looking like an Entity Relationship Diagram (ERD) while preserving the identical C4 color palette, typography, and legend.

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

The Component diagram inspects the Web Application container, detailing its internal software modules, UI routing layers, and how each user role maps directly to specific operational components in accordance with the Use Case Diagram (UCD) and 6 Swimlanes.

```plantuml
@startuml c4v5_level3
!include <C4/C4_Component>

LAYOUT_WITH_LEGEND()

title Component Diagram - Web Application Container (RVTI Architecture)

' Actors arranged cleanly to match their functional domains
Person(purchasing, "Head of Purchasing\n(Primary User)", "Primary operator overseeing procurement, purchase orders, goods receipt, and AI restock advice.")
Person(sales, "Head of Sales", "Processes customer orders and generates sales invoices.")
Person(accounting, "Head of Accounting", "Audits sales invoices and inspects PAS 2 inventory valuations.")
Person(warehouse, "Warehousing Officer", "Manages warehouse stock levels, bin transfers, and stock adjustments.")

Container_Boundary(web, "Web Application Container (Frappe Framework / inventory_app)") {

    ' Functional Modules matching UCD & Swimlanes
    Component(po_mod, "Purchase Order Module", "RVTIPurchaseOrder / views-orders.js", "[Create Purchase Order] Authorizes POs and evaluates supplier terms.")
    Component(grn_mod, "Goods Receipt Note (GRN) Module", "RVTIStockEntry (Receipt)", "[Acknowledge GRN] Reconciles incoming shipments against POs.")
    Component(sales_mod, "Sales Invoicing Module", "RVTISalesInvoice, RVTICustomer", "[Generate Sales Invoice] Processes orders, verifies stock, and generates invoices.")
    Component(report_mod, "Reporting & Valuation Module", "Frappe Reports, PAS 2 Engine", "[Manage Reports] Generates operational reports and PAS 2 stock valuation.")
    Component(auth_mod, "User Management & Auth Module", "auth.py / Frappe User", "[Manage User] Authentication, session security, and role-based permissions.")

    Component(inv_mod, "Inventory Management Module", "RVTIItem, RVTIWarehouse", "[Manage Inventory] Tire catalog, warehouse bins, stock transfers, and balances.")
    Component(ai_conn, "AI Advisory Connector (HITL)", "Python REST Client", "Human-in-the-Loop bridge for duplicate PO warnings and restock suggestions.")
}

' External Backends
Container(ai_svc, "AI Service Container", "Python FastAPI", "Advisory microservice for duplicate PO matching and restock forecasting.")
ContainerDb(db, "MariaDB Database", "MariaDB 10.6", "Centralized persistence for inventory, orders, invoices, and audit logs.")

' --- Direct Role Connections ---
' Head of Purchasing (Primary) -> Procurement & Receiving
Rel(purchasing, po_mod, "Creates & approves POs (w/ AI advice)", "HTTPS")
Rel(purchasing, grn_mod, "Acknowledges GRN receipts", "HTTPS")

' Head of Sales & Accounting -> Sales & Reports
Rel(sales, sales_mod, "Generates customer invoices", "HTTPS")
Rel(accounting, sales_mod, "Audits sales invoices", "HTTPS")
Rel(accounting, report_mod, "Inspects PAS 2 inventory valuation", "HTTPS")

' Warehousing Officer -> Inventory
Rel(warehouse, inv_mod, "Manages inventory & stock levels", "HTTPS")

' --- Inter-Module Flow ---
Rel(grn_mod, inv_mod, "Increments stock upon receipt")
Rel(sales_mod, inv_mod, "Validates availability & decrements stock")
Rel(po_mod, inv_mod, "Monitors low-stock reorder thresholds")

' --- AI Advisory Flow (HITL) ---
Rel(po_mod, ai_conn, "Submits draft PO for duplicate checks")
Rel(inv_mod, ai_conn, "Sends stock velocity data")
Rel(ai_conn, ai_svc, "REST / HTTP: 8001")

' --- Persistence (Cleanly routed to MariaDB) ---
Rel(inv_mod, db, "SQL: Stocks & items")
Rel(po_mod, db, "SQL: Purchase orders")
Rel(sales_mod, db, "SQL: Invoices")
Rel(report_mod, db, "SQL: Ledgers & reports")

@enduml
```

---

## Level 4 — Deployment Diagram (Infrastructure & Runtime Topology)
**PlantUML File:** [`c4v5_level4.puml`](c4v5_level4.puml) | **Rendered Image:** [`c4v5_level4.png`](c4v5_level4.png)

![Level 4 — Deployment Diagram](c4v5_level4.png)

Level 4 illustrates the concrete physical and virtual deployment topology of the RVTI system, adhering to standard C4 deployment syntax (`!include <C4/C4_Deployment>`). It maintains the exact same visual design language, color scheme, and typography as Levels 1, 2, and 3, eliminating any outlier formatting or confusion with database Entity Relationship Diagrams (ERDs).

### 🧒 Plain-English Explanation (Infrastructure & Deployment Architecture)
1. **Client Tier:** Corporate workstations running Google Chrome, Microsoft Edge, or Mozilla Firefox connect securely via HTTPS on Port 8000.
2. **Server Host:** An on-premise or cloud Linux host (Ubuntu Linux 22.04 LTS) running the Docker Compose container engine.
3. **Containerized Services:** 
   - **Web Application Container:** Hosts Frappe Framework v15, REST endpoints, and UI views (Port 8000 exposed).
   - **AI Service Container:** Isolated Python FastAPI microservice (Port 8001 internal).
   - **Cache & Task Queue:** Redis 7 managing user sessions and asynchronous task dispatching (Port 6379 internal).
   - **Background Worker:** Frappe Worker consumer executing background report generation.
   - **Relational Database:** MariaDB 10.6 persisting all transactional tables and audit records (Port 3306 internal).

```plantuml
@startuml c4v5_level4
!include <C4/C4_Deployment>

LAYOUT_WITH_LEGEND()

title Deployment Diagram - RVTI Inventory Management System

Deployment_Node(office, "RVTI Head Office & Workstations", "Enterprise LAN") {
    Deployment_Node(client_pc, "Client Workstation", "Windows 10 / 11") {
        Container(browser, "Web Browser", "Chrome / Edge / Firefox", "User interface for Head of Purchasing, Warehousing Officer, Head of Sales, and Head of Accounting.")
    }
}

Deployment_Node(server_host, "RVTI Server Infrastructure", "Ubuntu Linux 22.04 LTS") {
    Deployment_Node(docker, "Docker Runtime Environment", "Docker Compose v2.x") {
        Container(web, "Web Application Container", "Frappe Framework v15 / Python / JS", "Delivers dynamic role workspaces, procurement workflows, and REST endpoints. Exposed Port 8000.")
        Container(ai_svc, "AI Service Container", "Python FastAPI / Uvicorn", "Advisory microservice executing duplicate PO matching and restock forecasting. Internal Port 8001.")
        ContainerDb(redis, "Cache & Task Queue", "Redis 7", "In-memory session storage and asynchronous job message queue. Internal Port 6379.")
        Container(worker, "Background Worker", "Frappe Worker Process", "Consumes asynchronous jobs from Redis queue for scheduled report compilation and alerts.")
        ContainerDb(db, "Relational Database", "MariaDB 10.6", "Centralized persistence for items, purchase orders, invoices, users, and audit logs. Internal Port 3306.")
    }
}

' External User Access
Rel(browser, web, "Accesses system dashboards and APIs", "HTTPS: 8000")

' Internal Container Communication
Rel(web, ai_svc, "Requests advisory recommendations", "REST / HTTP: 8001")
Rel(web, redis, "Caches sessions and enqueues jobs", "TCP: 6379")
Rel(redis, worker, "Dispatches background tasks", "TCP: 6379")
Rel(worker, db, "Stores compiled reports", "SQL: 3306")
Rel(web, db, "Reads and writes transactional records", "SQL: 3306")
Rel(ai_svc, db, "Reads historical training data (Read-only)", "SQL: 3306")

@enduml
```

---

## Actor–Module & Swimlane Traceability Matrix

| Swimlane ID & Process | Primary Actor | C4 Level 3 Component | C4 Level 4 Deployment Target |
|:---|:---|:---|:---|
| **01. Manage Users** | System Administrator | User & Access Control Module | `Web App Container` (Port 8000) & `MariaDB` (Port 3306) |
| **02. Acknowledge GRN** | Warehousing Officer | Receiving & GRN Module | `Web App Container` & `MariaDB` |
| **03. Manage Inventory** | Head of Purchasing / Warehousing | Inventory & Warehouse Module | `Web App Container` & `MariaDB` |
| **04. Create Purchase Order** | Head of Purchasing | Procurement & PO Module + AI Connector | `Web App Container` & `AI Service Container` (Port 8001) |
| **05. Generate Sales Invoice** | Head of Sales | Sales Invoicing Module | `Web App Container` & `MariaDB` |
| **06. Manage Reports** | Head of Accounting | Stock Analysis & Reporting Module | `Web App Container`, `Redis` (Port 6379), `Background Worker`, & `MariaDB` |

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
| [`c4v5_level4.puml`](c4v5_level4.puml) | PlantUML | Level 4: Deployment Diagram Source (Infrastructure & Topology) |

---

## Detailed Level 4 Deployment & Defense Breakdown

### 1. Two Main Physical Environments (Nodes)

#### A. Client Environment: **RVTI Head Office & Workstations** *(Enterprise LAN)*
* **Hardware/OS:** Client Workstations running **Windows 10 / 11**.
* **Software:** Modern Web Browsers (**Chrome / Edge / Firefox**).
* **Who uses it:** All 4 internal roles (*Head of Purchasing, Warehousing Officer, Head of Sales, Head of Accounting*).
* **Connection:** Reaches the server over the office LAN using secure **`HTTPS` on Port 8000**.

#### B. Server Environment: **RVTI Server Infrastructure** *(Ubuntu Linux 22.04 LTS)*
Runs a **Docker Runtime Environment (Docker Compose v2.x)** managing **5 isolated containers**:

1. **Web Application Container** *(Frappe Framework v15 / Python / JS)*
   * Hosts dynamic role workspaces, procurement forms, and REST endpoints.
   * **The only container exposed to users** (Published on **Port 8000**).
2. **AI Service Container** *(Python FastAPI / Uvicorn)*
   * Isolated microservice running duplicate PO matching and restock forecasting.
   * Runs internally on **Port 8001**.
3. **Cache & Task Queue** *(Redis 7)*
   * In-memory storage for user login sessions and message queues for async tasks.
   * Runs internally on **Port 6379**.
4. **Background Worker** *(Frappe Worker Process)*
   * Pulls heavy background jobs from Redis (e.g., compiling large PAS 2 valuation reports without freezing the web UI).
5. **Relational Database** *(MariaDB 10.6)*
   * Central database persisting tire items, purchase orders, sales invoices, users, and immutable audit logs.
   * Runs internally on **Port 3306**.

---

### 2. Network Protocols & Port Connections

| Source | Target | Protocol & Port | Purpose |
| :--- | :--- | :--- | :--- |
| **Client Browsers** | **Web Application** | `HTTPS : 8000` | End users accessing screens & forms |
| **Web Application** | **AI Service** | `REST / HTTP : 8001` | Sending draft orders for duplicate & restock checks |
| **Web Application** | **Redis** | `TCP : 6379` | Storing session keys and queuing background tasks |
| **Redis** | **Background Worker** | `TCP : 6379` | Dispatching scheduled jobs to the worker |
| **Background Worker** | **MariaDB** | `SQL : 3306` | Saving completed report batches into the database |
| **Web Application** | **MariaDB** | `SQL : 3306` | Reading and writing all live ERP transactions |
| **AI Service** | **MariaDB** | `SQL : 3306` | Read-only access to historical sales & order data |

---

### 3. Key Points to Highlight in Your Defense
* **Network Security / Isolation:** Only Port 8000 is open to users. MariaDB (3306), Redis (6379), and AI Service (8001) are sealed inside the internal Docker network.
* **Non-blocking Performance:** Redis and Background Worker ensure heavy reporting calculations never slow down the live cashier or purchasing screens.
* **100% C4 Visual Harmony:** It uses the official C4 Deployment standard (`!include <C4/C4_Deployment>`), so it has the **exact same color palette, borders, fonts, and legend** as Levels 1, 2, and 3.


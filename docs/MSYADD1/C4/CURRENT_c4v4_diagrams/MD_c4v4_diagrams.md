# C4 Diagrams – RVTI Inventory Management System (v4)

> **Updated from v3** to restore all 4 internal actors across all diagram levels,
> aligning with the Use Case Diagram (UCD) and Swimlane Diagrams.
>
> **Key Changes from v3:**
> - **Level 1 (System Context):** All 4 internal users (Head of Purchasing, Head of Sales, Head of Accounting, Warehousing Officer) are now `Person(...)` with **direct HTTPS access** to the system. No longer marked as `Person_Ext`.
> - **Level 2 (Containers):** Grouped under **"RVTI Internal Users"** — all 4 actors access the Web Application via browser (HTTPS).
> - **Level 3 (Components):** Each actor is now mapped to their **specific modules**:
>   - **Head of Purchasing** → Procurement & Receiving, Inventory & Pricing, AI Assistant Connector (HITL)
>   - **Warehousing Officer** → Stock Monitoring, Procurement & Receiving (GRN)
>   - **Head of Accounting** → Stock Analysis & Reporting (PAS 2 Valuation)
>   - **Head of Sales** → Inventory & Stock Availability Inquiry
>   - **All actors** → User Account Module (Login / Logout / Auth)
> - **Level 4 (Deployment):** Docker containerized deployment on Linux server with secure browser access (Port 8000) for all internal users.

---

## Level 1 – System Context

![Level 1 – System Context](c4v4_level1.png)

```plantuml
@startuml
!include <C4Context>

title System Context - RVTI Inventory Management System

Person(user, "Head of Purchasing", "Primary direct user. Manages inventory, issues purchase orders, records goods received, and monitors stock.")
Person(salesHead, "Head of Sales", "Views stock availability and sales invoice data.")
Person(acctHead, "Head of Accounting", "Reviews inventory valuation and PAS 2 compliance reports.")
Person(warehouseOfficer, "Warehousing Officer", "Receives and reconciles stock movement and GRN data.")

System(ims, "RVTI Inventory Management System", "Frappe/ERPNext-based system with AI-assisted stock monitoring, duplicate PO detection, and purchasing recommendations (HITL).")

System_Ext(supplier, "Supplier", "External vendor fulfilling purchase orders.")

Rel(user, ims, "Manages inventory, POs, and reports", "HTTPS")
Rel(salesHead, ims, "Views stock & invoice data", "HTTPS")
Rel(acctHead, ims, "Reviews valuation & audit reports", "HTTPS")
Rel(warehouseOfficer, ims, "Receives stock movement data", "HTTPS")

Rel(ims, supplier, "Sends purchase orders", "Email")

@enduml
```

---

## Level 2 – Container Diagram

![Level 2 – Container Diagram](c4v4_level2.png)

```plantuml
@startuml
!include <C4Container>

title Container Diagram - RVTI Inventory Management System

Person(user, "Head of Purchasing", "Primary direct user managing inventory and purchase orders.")
Person(salesHead, "Head of Sales", "Views stock and invoice data.")
Person(acctHead, "Head of Accounting", "Reviews valuation and audit reports.")
Person(warehouseOfficer, "Warehousing Officer", "Receives and reconciles stock and GRN data.")

System_Boundary(ims, "RVTI Inventory Management System (Docker / Cloud)") {
    Container(web, "Web Application", "Frappe / ERPNext", "UI and core business logic for inventory, purchasing, and reporting.")
    Container(ai_module, "AI Service", "Python", "Stock alerts, duplicate PO detection, and HITL recommendations.")
    Container(cache, "Redis", "Redis", "Caches session data and queues background tasks.")
    Container(worker, "Background Worker", "Frappe Worker", "Processes queued tasks and report generation.")
    ContainerDb(db, "Database", "MariaDB", "Stores inventory records, orders, and reports.")
}

Rel(user, web, "Uses system via browser", "HTTPS")
Rel(salesHead, web, "Uses system via browser", "HTTPS")
Rel(acctHead, web, "Uses system via browser", "HTTPS")
Rel(warehouseOfficer, web, "Uses system via browser", "HTTPS")

Rel(web, db, "Reads & writes data", "SQL")
Rel(web, ai_module, "Requests stock analysis & recommendations", "REST/HTTP")
Rel(web, cache, "Queues background tasks", "TCP")
Rel(cache, worker, "Dispatches queued jobs", "TCP")
Rel(worker, db, "Saves job results and reports", "SQL")

@enduml
```

---

## Level 3 – Component Diagram

![Level 3 – Component Diagram](c4v4_level3.png)

```plantuml
@startuml
!include <C4Component>

title Component Diagram - Inside the Web Application (Frappe/ERPNext)

Person(user, "Head of Purchasing", "Primary direct user managing inventory, purchasing, and stock operations.")
Person(warehouseOfficer, "Warehousing Officer", "Receives and reconciles stock movement and GRN data.")
Person(acctHead, "Head of Accounting", "Reviews inventory valuation and PAS 2 reports.")
Person(salesHead, "Head of Sales", "Views stock availability and invoice data.")

ContainerDb(db, "Database", "MariaDB", "Stores user accounts, inventory records, POs, GRNs, and reports.")
Container(ai_service, "AI Service", "Python", "Analyzes stock for non/slow-moving items, alerts, and duplicate POs.")

Container_Boundary(web, "Web Application (Frappe/ERPNext)") {
    Component(auth, "User Account Module", "Frappe Auth", "Handles user login, registration, session management, and role-based permissions.")
    Component(pricing, "Inventory & Pricing Module", "Frappe Stock & Price Rules", "Manages item master/SKUs, product prices, stock levels, and reorder points.")
    Component(procurement, "Procurement & Receiving Module", "Frappe Buying & Stock Entry", "Manages purchase orders, supplier details, duplicate PO flags, and GRN processing.")
    Component(monitoring, "Stock Monitoring Module", "Frappe Stock Ledger", "Tracks real-time stock levels, movement history, and threshold-based stock alerts.")
    Component(reporting, "Stock Analysis & Reporting", "Frappe Reports", "Generates reports on stock status, non- and slow-moving items, and PAS 2 valuation.")
    Component(ai_bridge, "AI Assistant Connector (HITL)", "Python REST Client", "Submits stock data to AI Service and presents recommendations for human approval.")
    Component(sales_inquiry, "Inventory & Stock Availability Inquiry", "Frappe Stock Module (Read)", "Provides read access to stock availability and item catalog for sales coordination.")
}

Rel(user, auth, "Logs in & manages session", "HTTPS")
Rel(warehouseOfficer, auth, "Logs in & manages session", "HTTPS")
Rel(acctHead, auth, "Logs in & manages session", "HTTPS")
Rel(salesHead, auth, "Logs in & manages session", "HTTPS")

Rel(user, procurement, "Creates POs & validates GRN", "HTTPS")
Rel(user, pricing, "Manages stock items & prices", "HTTPS")
Rel(user, ai_bridge, "Reviews & approves recommendations", "HTTPS")

Rel(warehouseOfficer, monitoring, "Monitors stock levels & movement", "HTTPS")
Rel(warehouseOfficer, procurement, "Receives GRN & reconciles goods", "HTTPS")

Rel(acctHead, reporting, "Views reports & analytics", "HTTPS")
Rel(salesHead, sales_inquiry, "Views stock availability", "HTTPS")

Rel(auth, db, "Validates credentials", "SQL")
Rel(pricing, db, "Reads/writes stock & pricing", "SQL")
Rel(procurement, db, "Reads/writes POs & GRN", "SQL")
Rel(monitoring, db, "Logs & checks stock movement", "SQL")
Rel(reporting, db, "Queries data for reports", "SQL")
Rel(sales_inquiry, db, "Reads stock availability", "SQL")

Rel(ai_bridge, db, "Fetches stock data", "SQL")
Rel(ai_bridge, ai_service, "Submits data, receives recommendations", "REST/HTTP")

@enduml
```

---

## Level 4 – Deployment Diagram

![Level 4 – Deployment Diagram](c4v4_level4.png)

```plantuml
@startuml
!include <C4Deployment>

title Deployment Diagram - RVTI Inventory Management System

Deployment_Node(cloud, "Cloud / RVTI Office Server", "Linux Server") {
    Deployment_Node(docker, "Docker Environment") {
        Container(web, "Web Application", "Frappe/ERPNext", "Core inventory system UI and business logic.")
        Container(ai_module, "AI Service", "Python FastAPI", "AI analysis, stock alerts, duplicate PO detection.")
        Container(worker, "Background Worker", "Frappe Worker", "Async job processing and scheduled tasks.")
        Container(cache, "Redis", "Redis 7", "Session cache and task queue.")
        ContainerDb(db, "Database", "MariaDB 10.6", "All persistent system data.")
    }
}

Deployment_Node(client, "Client Device", "Office Workstation / Any Browser") {
    Container(browser, "Web Browser", "Chrome / Edge / Firefox", "Internal users (Purchasing, Warehouse, Accounting, Sales) access the system via HTTPS.")
}

Rel(browser, web, "HTTPS", "Port 8000")
Rel(web, ai_module, "REST/HTTP", "Internal Docker network")
Rel(web, cache, "TCP", "Internal Docker network")
Rel(cache, worker, "TCP", "Internal Docker network")
Rel(web, db, "SQL", "Internal Docker network")
Rel(worker, db, "SQL", "Internal Docker network")

@enduml
```

---

## Actor–Module Mapping Summary

| Actor                  | Modules Accessed                                              |
|------------------------|---------------------------------------------------------------|
| Head of Purchasing     | User Account, Procurement & Receiving, Inventory & Pricing, AI Connector |
| Warehousing Officer    | User Account, Stock Monitoring, Procurement & Receiving (GRN) |
| Head of Accounting     | User Account, Stock Analysis & Reporting (PAS 2)             |
| Head of Sales          | User Account, Inventory & Stock Availability Inquiry         |

---

## Architectural Rationale: AI as a Container/Service vs. Actor

A common question in architecture reviews is: *"Why is the AI not modeled as an Actor?"*

1. **C4 Model Specification (Simon Brown):**
   - In the C4 model, an **Actor (`Person`)** represents a **human user** (roles, personas, human stakeholders). Software services, scripts, and machine learning models are strictly prohibited from being modeled as `Person` actors.
2. **Human-in-the-Loop (HITL) Design:**
   - The AI in the RVTI system is **not an autonomous decision-maker**. It does not independently issue purchase orders or alter inventory balances.
   - It functions as an **advisory and predictive service**: it analyzes stock movements, flags duplicate POs, and generates recommendation options.
   - The **Head of Purchasing** remains the authoritative human actor who reviews, approves, and commits any action recommended by the AI.
3. **Representation Across C4 Layers:**
   - **Level 1 (System Context):** Described as an internal capability of the core system (*"...with AI-assisted stock monitoring, duplicate PO detection, and recommendations (HITL)"*).
   - **Level 2 (Containers):** Modeled as an internal container: **`AI Service` [Python]**, communicating via REST/HTTP with the Web Application.
   - **Level 3 (Components):** Modeled as an internal component: **`AI Assistant Connector (HITL)` [Python REST Client]**, which interfaces with the AI Service and presents suggestions to the human user.

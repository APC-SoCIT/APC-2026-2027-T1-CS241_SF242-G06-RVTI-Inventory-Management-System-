# C4 Diagrams - RVTI Inventory Management System (v3)

> **Updated & Simplified from v2** to align with the Rallyetech SSYADD Midterm Paper and Use Case Diagram (UCD).
>
> **Key Refinements:**
> - **Level 1 (System Context):** Highlights the Head of Purchasing as primary direct actor, while clearly indicating indirect beneficiaries (Head of Sales, Head of Accounting, Warehousing Officer) and external Suppliers.
> - **Level 2 (Containers):** Clean 5-container architecture (Web App, AI Service with HITL, Redis, Background Worker, MariaDB).
> - **Level 3 (Components):** Streamlined from 12 granular entities into **6 cohesive core modules** directly mapping to the system's UCD functional areas.
> - **Level 4 (Deployment):** Docker containerized deployment on Linux server with secure client browser access.

---

## Level 1 - System Context

![Level 1 - System Context](c4v3_diagrams-LEVEL%201.png)

```plantuml
@startuml
!include <C4Context>

title System Context - RVTI Inventory Management System

Person(user, "Head of Purchasing", "Primary direct user. Manages inventory, issues purchase orders, records goods received, and monitors stock.")

System(ims, "RVTI Inventory Management System", "Frappe/ERPNext-based system with AI-assisted stock monitoring, duplicate PO detection, and purchasing recommendations (HITL).")

System_Ext(supplier, "Supplier", "External vendor fulfilling purchase orders.")

Person_Ext(salesHead, "Head of Sales", "Receives stock availability and invoice data.")
Person_Ext(acctHead, "Head of Accounting", "Receives inventory valuation and PAS 2 reports.")
Person_Ext(warehouseOfficer, "Warehousing Officer", "Receives real-time stock movement data.")

Rel(user, ims, "Manages inventory, POs, and reports", "HTTPS")
Rel(ims, supplier, "Sends purchase orders", "Email")
Rel(ims, salesHead, "Stock & invoice visibility", "Reports")
Rel(ims, acctHead, "Inventory valuation & audit", "Reports")
Rel(ims, warehouseOfficer, "Stock movement data", "Reports")

@enduml
```

---

## Level 2 - Container Diagram

![Level 2 - Container Diagram](c4v3_diagrams-LEVEL%202.png)

```plantuml
@startuml
!include <C4Container>

title Container Diagram - RVTI Inventory Management System

Person(user, "Head of Purchasing", "Sole direct user managing inventory and purchase orders.")

System_Boundary(ims, "RVTI Inventory Management System (Docker / Cloud)") {
    Container(web, "Web Application", "Frappe / ERPNext", "UI and core business logic for inventory, purchasing, and reporting.")
    Container(ai_module, "AI Service", "Python", "Stock alerts, duplicate PO detection, and recommendations (HITL).")
    Container(cache, "Redis", "Redis", "Caches session data and queues background tasks.")
    Container(worker, "Background Worker", "Frappe Worker", "Processes queued tasks and report generation.")
    ContainerDb(db, "Database", "MariaDB", "Stores inventory records, orders, and reports.")
}

Rel(user, web, "Uses system via browser", "HTTPS")
Rel(web, db, "Reads & writes data", "SQL")
Rel(web, ai_module, "Requests stock analysis & recommendations", "REST/HTTP")
Rel(web, cache, "Queues background tasks", "TCP")
Rel(cache, worker, "Dispatches queued jobs", "TCP")
Rel(worker, db, "Saves job results and reports", "SQL")

@enduml
```

---

## Level 3 - Component Diagram

![Level 3 - Component Diagram](c4v3_diagrams-LEVEL%203.png)

```plantuml
@startuml
!include <C4Component>

title Component Diagram - Inside the Web Application (Frappe/ERPNext)

Person(user, "Head of Purchasing", "Primary direct user managing inventory, purchasing, and stock operations.")
ContainerDb(db, "Database", "MariaDB", "Stores user accounts, inventory records, POs, GRNs, and reports.")
Container(ai_service, "AI Service", "Python", "Analyzes stock for non/slow-moving items, alerts, and duplicate POs.")

Container_Boundary(web, "Web Application (Frappe/ERPNext)") {

    Component(auth, "User Account Module", "Frappe Auth", "Handles user login, registration, session management, and role-based permissions.")

    Component(inventory, "Inventory & Pricing Module", "Frappe Stock & Price Rules", "Manages item master/SKUs, product prices, stock levels, and reorder points.")

    Component(procurement, "Procurement & Receiving Module", "Frappe Buying & Stock Entry", "Manages purchase orders, supplier details, duplicate PO flags, and Goods Received Notes (GRN).")

    Component(monitoring, "Stock Monitoring Module", "Frappe Stock Ledger", "Tracks real-time stock levels, movement history, and threshold-based stock alerts.")

    Component(reporting, "Stock Analysis & Reporting", "Frappe Reports", "Generates reports on stock status, non- and slow-moving items, and PAS 2 accounting valuation.")

    Component(ai_bridge, "AI Assistant Connector (HITL)", "Python REST Client", "Submits stock data to AI Service and presents recommendations for human approval.")
}

Rel(user, auth, "Logs in & manages session", "HTTPS")
Rel(user, inventory, "Manages stock items & prices", "HTTPS")
Rel(user, procurement, "Creates POs & validates GRN", "HTTPS")
Rel(user, reporting, "Views reports & analytics", "HTTPS")
Rel(user, ai_bridge, "Reviews & approves recommendations", "HTTPS")

Rel(auth, db, "Validates credentials", "SQL")
Rel(inventory, db, "Reads/writes stock & pricing", "SQL")
Rel(procurement, db, "Reads/writes POs & GRN", "SQL")
Rel(monitoring, db, "Logs & checks stock movement", "SQL")
Rel(reporting, db, "Queries data for reports", "SQL")

Rel(ai_bridge, db, "Fetches stock data", "SQL")
Rel(ai_bridge, ai_service, "Submits data, receives recommendations", "REST/HTTP")

@enduml
```

---

## Level 4 - Deployment Diagram

![Level 4 - Deployment Diagram](c4v3_diagrams-LEVEL%204.png)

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

Deployment_Node(client, "Client Device", "Office Computer / Any Browser") {
    Container(browser, "Web Browser", "Chrome / Edge / Firefox", "User accesses the system via HTTPS.")
}

Rel(browser, web, "HTTPS", "Port 8000")
Rel(web, ai_module, "REST/HTTP", "Internal Docker network")
Rel(web, cache, "TCP", "Internal Docker network")
Rel(cache, worker, "TCP", "Internal Docker network")
Rel(web, db, "SQL", "Internal Docker network")
Rel(worker, db, "SQL", "Internal Docker network")

@enduml
```

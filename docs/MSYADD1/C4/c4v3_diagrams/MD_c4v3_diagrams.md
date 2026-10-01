# C4 Diagrams - RVTI Inventory Management System (v3)

> **Updated from v2** to align with the Rallyetech SSYADD Midterm Paper.
>
> **Changes:**
> - Level 1: Added indirect stakeholders (Head of Sales, Head of Accounting, Warehousing Officer)
> - Level 2: Clarified AI Service scope (HITL, stock alerts, duplicate PO detection)
> - Level 3: Added Sales Invoice, Product Pricing, Dashboard, Supplier Management, Customer Management, and Document Management; expanded AI Connector description with HITL / alerts / duplicate detection
> - Level 4: New deployment diagram

---

## Level 1 - System Context

@startuml
!include <C4Context>

title System Context - RVTI Inventory Management System

Person(user, "Head of Purchasing", "Sole direct user. Monitors stock levels, issues purchase orders, records incoming goods, identifies slow-moving stock, and generates inventory reports.")

Person_Ext(salesHead, "Head of Sales", "Indirect beneficiary. Receives accurate stock visibility and streamlined invoicing data from the system.")
Person_Ext(acctHead, "Head of Accounting", "Indirect beneficiary. Receives PAS/PFRS-compliant records for reconciliation and cost control.")
Person_Ext(warehouseOfficer, "Warehousing Officer", "Indirect beneficiary. Benefits from real-time stock movement monitoring and slow-moving stock identification.")

System(ims, "RVTI Inventory Management System", "Frappe/ERPNext-based inventory management platform with an AI-assisted module for stock alerts, duplicate PO detection, and purchasing recommendations. Human-in-the-Loop (HITL) ensures all AI outputs require user approval.")

System_Ext(supplier, "Supplier", "External vendor that fulfills purchase orders and delivers goods to RVTI warehouse.")

Rel(user, ims, "Manages inventory, creates purchase orders, records GRN, monitors stock, and views reports", "HTTPS")
Rel(ims, supplier, "Issues purchase orders", "Manual / Email")
Rel(ims, salesHead, "Provides stock visibility and invoice data", "Reports")
Rel(ims, acctHead, "Provides PAS 2-compliant inventory records", "Reports")
Rel(ims, warehouseOfficer, "Provides real-time stock movement data", "Reports")

@enduml

---

## Level 2 - Container Diagram

@startuml
!include <C4Container>

title Container Diagram - RVTI Inventory Management System

Person(user, "Head of Purchasing", "Sole direct user managing inventory and purchase orders.")

System_Boundary(ims, "RVTI Inventory Management System (Docker / Cloud)") {
    Container(web, "Web Application", "Frappe / ERPNext", "User interface and core business logic for inventory, purchasing, GRN, sales invoicing, and reporting.")
    Container(ai_module, "AI Service", "Python", "Analyzes stock data to provide purchasing recommendations, detect duplicate purchase orders, and trigger low-stock alerts. All outputs require HITL approval.")
    Container(cache, "Redis", "Redis", "Caches session data and queues background tasks.")
    Container(worker, "Background Worker", "Frappe Worker", "Processes queued tasks, generates reports, and runs scheduled stock-level checks.")
    ContainerDb(db, "Database", "MariaDB", "Stores all inventory records, purchase orders, GRNs, sales invoices, supplier/customer data, and reports.")
}

Rel(user, web, "Uses system via browser", "HTTPS")
Rel(web, db, "Reads & writes data", "SQL")
Rel(web, ai_module, "Submits stock data; receives recommendations, alerts, and duplicate flags", "REST/HTTP")
Rel(web, cache, "Queues background tasks and stores session data", "TCP")
Rel(cache, worker, "Dispatches queued jobs", "TCP")
Rel(worker, db, "Saves job results and generated reports", "SQL")

@enduml

---

## Level 3 - Component Diagram

@startuml
!include <C4Component>

title Component Diagram - Inside the Web Application (Frappe/ERPNext)

Person(user, "Head of Purchasing", "Primary and sole direct user of the system.")
ContainerDb(db, "Database", "MariaDB", "Persists all inventory, order, GRN, invoice, supplier, customer, document, and report data.")
Container(ai_module, "AI Service", "Python", "Returns purchasing recommendations, low-stock alerts, and duplicate PO flags. All outputs subject to HITL approval by the Head of Purchasing.")

Container_Boundary(web, "Web Application (Frappe/ERPNext)") {

    Component(login, "Authentication Module", "Frappe Auth", "Manages user login, registration, logout, session validation, and role-based access control.")

    Component(dashboard, "Dashboard", "Frappe Dashboard", "Provides real-time overview of total products, suppliers, customers, and sales. Displays stock status charts (in stock, low, out of stock, in transit) and recent activity feed.")

    Component(inventory, "Inventory Manager", "Frappe Stock Module", "Manages product records (SKU, category, unit, unit price, reorder level), stock quantities, bulk updates, and import/export of inventory data.")

    Component(pricing, "Product Pricing Module", "Frappe Pricing Rules", "Records and updates product prices. Supports price validity checks and recomputation of quotations based on updated pricing.")

    Component(orders, "Purchase Order Manager", "Frappe Buying Module", "Creates, tracks, and manages purchase orders issued to suppliers. Flags potential duplicate orders.")

    Component(grn, "Goods Received Note (GRN)", "Frappe Stock Entry", "Records and validates goods received from suppliers into the warehouse. Updates stock quantities upon acceptance.")

    Component(sales_invoice, "Sales Invoice Module", "Frappe Accounts / Selling", "Generates and manages sales invoices linked to inventory transactions. Supports invoice-to-inventory reconciliation.")

    Component(reports, "Report Generator", "Frappe Reports", "Generates and exports inventory reports: stock levels, slow-moving items, purchase history, accounting ledger, and sales summaries. Supports PAS 2 compliance.")

    Component(suppliers, "Supplier Management", "Frappe Supplier Module", "Centralizes supplier records including contact details, payment terms, and purchase history. Supports procurement tracking and supplier communication.")

    Component(customers, "Customer Management", "Frappe Customer Module", "Manages customer profiles including contact info, billing/shipping addresses, and communication history.")

    Component(documents, "Document Management", "Frappe File Manager", "Uploads, stores, and manages inventory documents (invoices, POs, shipping docs, bills of lading). Supports automated data extraction and manual entry.")

    Component(ai_bridge, "AI Connector (HITL)", "Python REST Client", "Reads current stock data, submits it to the AI Service, and presents recommendations, low-stock alerts, and duplicate PO flags to the Head of Purchasing for human review and approval before any action is taken.")
}

Rel(user, login, "Submits login credentials / registers / logs out", "HTTPS")
Rel(user, dashboard, "Views real-time stock overview and recent activity", "HTTPS")
Rel(user, inventory, "Views, updates, imports, and exports stock records", "HTTPS")
Rel(user, pricing, "Records and updates product prices", "HTTPS")
Rel(user, orders, "Creates and manages purchase orders", "HTTPS")
Rel(user, grn, "Records incoming goods from suppliers", "HTTPS")
Rel(user, sales_invoice, "Generates and manages sales invoices", "HTTPS")
Rel(user, reports, "Requests and views generated inventory and accounting reports", "HTTPS")
Rel(user, suppliers, "Views and manages supplier information", "HTTPS")
Rel(user, customers, "Views and manages customer profiles", "HTTPS")
Rel(user, documents, "Uploads and manages inventory documents", "HTTPS")
Rel(user, ai_bridge, "Reviews AI recommendations, alerts, and duplicate flags; approves or rejects", "HTTPS")

Rel(login, db, "Validates credentials and manages sessions", "SQL")
Rel(dashboard, db, "Queries real-time stock and activity data", "SQL")
Rel(inventory, db, "Reads and writes stock records", "SQL")
Rel(pricing, db, "Reads and writes product pricing data", "SQL")
Rel(orders, db, "Reads and writes purchase order data", "SQL")
Rel(grn, db, "Reads and writes goods received records", "SQL")
Rel(sales_invoice, db, "Reads and writes sales invoice and transaction data", "SQL")
Rel(reports, db, "Queries data to generate reports", "SQL")
Rel(suppliers, db, "Reads and writes supplier records", "SQL")
Rel(customers, db, "Reads and writes customer records", "SQL")
Rel(documents, db, "Stores and retrieves document metadata and extracted data", "SQL")
Rel(ai_bridge, db, "Reads current stock, pricing, and order data for AI analysis", "SQL")
Rel(ai_bridge, ai_module, "Submits stock data; receives recommendations, alerts, and duplicate PO flags", "REST/HTTP")

@enduml

---

## Level 4 - Deployment Diagram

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

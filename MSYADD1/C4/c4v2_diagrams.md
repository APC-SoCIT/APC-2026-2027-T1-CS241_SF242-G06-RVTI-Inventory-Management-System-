level 1

@startuml
!include <C4Context>

title System Context - RVTI Inventory Management System

Person(user, "Head of Purchasing", "Sole internal user who monitors stock levels, issues purchase orders, records incoming goods, and generates inventory reports.")

System(ims, "RVTI Inventory Management System", "ERPNext-based inventory management platform with an integrated AI module for on-demand stock analysis and purchasing recommendations.")

System_Ext(supplier, "Supplier", "External vendor that fulfills purchase orders and delivers goods to RVTI's warehouse.")

Rel(user, ims, "Manages inventory, creates orders, and views reports", "HTTPS")
Rel(ims, supplier, "Issues purchase orders", "Manual")

@enduml

level 2 

@startuml
!include <C4Container>

title Container Diagram - RVTI Inventory Management System

Person(user, "Head of Purchasing", "Sole internal user managing inventory and purchase orders.")

System_Boundary(ims, "RVTI Inventory Management System (Docker)") {
    Container(web, "Web Application", "Frappe / ERPNext", "User interface and core business logic for inventory.")
    Container(ai_module, "AI Service", "Python", "Analyzes stock data and provides purchasing recommendations.")
    Container(cache, "Redis", "Redis", "Caches session data and queues background tasks.")
    Container(worker, "Background Worker", "Frappe Worker", "Processes queued tasks and report generation.")
    ContainerDb(db, "Database", "MariaDB", "Stores inventory, orders, and reports.")
}

Rel(user, web, "Uses system", "HTTPS")
Rel(web, db, "Reads & writes data", "SQL")
Rel(web, ai_module, "Gets stock recommendations", "REST/HTTP")
Rel(web, cache, "Queues background tasks", "TCP")
Rel(cache, worker, "Dispatches jobs", "TCP")
Rel(worker, db, "Saves job & report results", "SQL")

@enduml


level 3

@startuml
!include <C4Component>

title Component Diagram - Inside the Web Application (Frappe/ERPNext)

Person(user, "Head of Purchasing", "Primary user of the system.")
ContainerDb(db, "Database", "MariaDB", "Persists all inventory, order, goods received, and report data.")
Container(ai_module, "AI Service", "Python", "Returns purchasing recommendations based on submitted stock data.")

Container_Boundary(web, "Web Application (Frappe/ERPNext)") {

    Component(login, "Authentication Module", "Frappe Auth", "Manages user login, session validation, and role-based access control.")

    Component(inventory, "Inventory Manager", "Frappe Stock Module", "Manages product records, stock quantities, and inventory updates.")

    Component(orders, "Purchase Order Manager", "Frappe Buying Module", "Creates, tracks, and manages purchase orders issued to suppliers.")

    Component(grn, "Goods Received Note", "Frappe Stock Entry", "Records and validates goods received from suppliers into the warehouse.")

    Component(reports, "Report Generator", "Frappe Reports", "Generates inventory, accounting, and sales invoice reports on demand.")

    Component(ai_bridge, "AI Connector", "Python REST Client", "Retrieves current stock data, submits it to the AI Service, and presents purchasing recommendations to the user for approval.")
}

Rel(user, login, "Submits login credentials", "HTTPS")
Rel(user, inventory, "Views and updates stock records", "HTTPS")
Rel(user, orders, "Creates and manages purchase orders", "HTTPS")
Rel(user, grn, "Records incoming goods from suppliers", "HTTPS")
Rel(user, reports, "Requests and views generated reports", "HTTPS")
Rel(user, ai_bridge, "Reviews and approves AI purchasing recommendations", "HTTPS")

Rel(login, db, "Validates user credentials and manages sessions", "SQL")
Rel(inventory, db, "Reads and writes stock records", "SQL")
Rel(orders, db, "Reads and writes purchase order data", "SQL")
Rel(grn, db, "Reads and writes goods received records", "SQL")
Rel(reports, db, "Queries data to generate reports", "SQL")

Rel(ai_bridge, db, "Reads current stock data for analysis", "SQL")
Rel(ai_bridge, ai_module, "Submits stock data, receives recommendations", "REST/HTTP")

@enduml

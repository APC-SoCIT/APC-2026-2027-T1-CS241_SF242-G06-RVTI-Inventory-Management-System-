level 1

@startuml
!include https://raw.githubusercontent.com/plantuml-stdlib/C4-PlantUML/master/C4_Context.puml

title System Context - RVTI Inventory Management System

Person(user, "Head of Purchasing", "Primary user responsible for managing inventory, purchase orders, and warehouse reports.")

System(ims, "RVTI Inventory Management System", "AI-assisted web system for managing inventory, purchase orders, goods receiving, and report generation.")

System_Ext(supplier, "Supplier", "External party that receives purchase orders and delivers goods to the warehouse.")

Rel(user, ims, "Manages inventory, creates orders, and views reports", "HTTPS")
Rel(ims, supplier, "Sends purchase orders", "Email / Manual")

@enduml

level 2 

@startuml
!include https://raw.githubusercontent.com/plantuml-stdlib/C4-PlantUML/master/C4_Container.puml

title Container Diagram - RVTI Inventory Management System

Person(user, "Head of Purchasing", "Primary user of the system.")
System_Ext(supplier, "Supplier", "Receives purchase orders from the system.")

System_Boundary(ims, "RVTI Inventory Management System (Docker)") {

    Container(web, "Web Application", "Frappe / ERPNext", "Provides the user interface for inventory management, purchasing, goods receiving, and report generation.")

    Container(ai_module, "AI Service", "Python", "Analyzes stock levels on demand and returns purchasing recommendations for user approval.")

    ContainerDb(db, "Database", "MariaDB", "Persists all inventory records, purchase orders, goods received notes, and reports.")

    Container(cache, "Cache & Message Broker", "Redis", "Caches session data and queues background jobs for the Frappe Worker.")

    Container(worker, "Background Worker", "Frappe Worker", "Executes queued background tasks such as report generation and scheduled jobs.")
}

Rel(user, web, "Accesses via browser", "HTTPS")
Rel(web, db, "Reads and writes inventory data", "SQL")
Rel(web, cache, "Caches data and queues jobs", "TCP")
Rel(cache, worker, "Delivers queued jobs for execution", "TCP")
Rel(web, ai_module, "Requests stock recommendations when stock is low", "REST/HTTP")
Rel(ai_module, db, "Reads current stock data", "SQL")
Rel(web, supplier, "Sends purchase orders", "Email / Manual")

@enduml


level 3

@startuml
!include https://raw.githubusercontent.com/plantuml-stdlib/C4-PlantUML/master/C4_Component.puml

title Component Diagram - Inside the Web Application (Frappe/ERPNext)

Person(user, "Head of Purchasing", "Primary user of the system.")
ContainerDb(db, "Database", "MariaDB", "Persists all inventory, order, and report data.")
Container(ai_module, "AI Service", "Python", "Returns stock replenishment recommendations on demand.")

Container_Boundary(web, "Web Application (Frappe/ERPNext)") {

    Component(login, "Authentication Module", "Frappe Auth", "Handles user login, session management, and access control.")

    Component(inventory, "Inventory Manager", "Frappe Stock Module", "Manages product records, stock quantities, and inventory updates.")

    Component(orders, "Purchase Order Manager", "Frappe Buying Module", "Creates, tracks, and manages purchase orders sent to suppliers.")

    Component(grn, "Goods Received Note", "Frappe Stock Entry", "Records and validates goods received from suppliers into the warehouse.")

    Component(reports, "Report Generator", "Frappe Reports", "Generates inventory, accounting, and sales invoice reports.")

    Component(ai_bridge, "AI Connector", "Python REST Client", "Requests stock recommendations from the AI Service and presents them to the user for approval.")
}

Rel(user, login, "Logs in with username and password", "HTTPS")
Rel(user, inventory, "Views and updates stock records", "HTTPS")
Rel(user, orders, "Creates and manages purchase orders", "HTTPS")
Rel(user, grn, "Records incoming goods from suppliers", "HTTPS")
Rel(user, reports, "Generates and views inventory and financial reports", "HTTPS")
Rel(user, ai_bridge, "Reviews and approves AI purchasing recommendations", "HTTPS")

Rel(inventory, db, "Reads and writes stock data", "SQL")
Rel(orders, db, "Reads and writes purchase order data", "SQL")
Rel(grn, db, "Reads and writes goods received records", "SQL")
Rel(reports, db, "Reads data to generate reports", "SQL")

Rel(ai_bridge, ai_module, "Requests recommendations, receives suggestions", "REST/HTTP")

@enduml

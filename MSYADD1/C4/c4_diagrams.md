@startuml
!include https://raw.githubusercontent.com/plantuml-stdlib/C4-PlantUML/master/C4_Context.puml

title Level 1 — System Context Diagram - RVTI Inventory Management System

Person(user, "Head of Purchasing", "The person who uses the app every day to manage stocks and orders.")

System(ims, "RVTI Inventory System", "The app that keeps track of all the products, orders, and reports for the warehouse.")

System_Ext(ai, "AI Assistant", "A smart helper that watches the stocks and tells the user what to do next.")

Rel(user, ims, "Uses to manage inventory, create orders, and view reports")
Rel(ai, ims, "Suggests actions like reordering stocks")
Rel(user, ai, "Reviews and approves AI suggestions")
@enduml

@startuml
!include https://raw.githubusercontent.com/plantuml-stdlib/C4-PlantUML/master/C4_Container.puml

title Level 2 — Container Diagram - RVTI Inventory Management System

Person(user, "Head of Purchasing", "The person who uses the app.")

System_Boundary(ims, "RVTI Inventory Management System (runs in Docker)") {
    Container(web, "Web App", "Frappe / ERPNext", "The screen the user sees and clicks on. Shows inventory, orders, and reports.")
    Container(ai_module, "AI Helper", "Python", "Watches the stock levels and sends suggestions to the user for approval.")
    ContainerDb(db, "Database", "MariaDB", "The filing cabinet. Stores all products, orders, invoices, and reports.")
    Container(cache, "Speed Booster", "Redis", "Remembers recent things so the app loads faster. Also handles background tasks.")
}

Rel(user, web, "Opens in browser, clicks buttons, fills in forms")
Rel(web, db, "Saves and reads inventory data")
Rel(web, cache, "Stores temporary data and runs background jobs")
Rel(web, ai_module, "Asks for suggestions when stock is low")
Rel(ai_module, db, "Reads stock data to make suggestions")
@enduml

@startuml
!include https://raw.githubusercontent.com/plantuml-stdlib/C4-PlantUML/master/C4_Component.puml

title Level 3 — Component Diagram - Inside the Web App (Frappe/ERPNext)

Person(user, "Head of Purchasing", "The user.")
ContainerDb(db, "Database", "MariaDB", "Stores everything.")
Container(ai_module, "AI Helper", "Python", "Gives suggestions.")

Container_Boundary(web, "Web App (Frappe/ERPNext)") {
    Component(login, "Login Gate", "Frappe Auth", "Checks who you are before letting you in.")
    Component(inventory, "Inventory Manager", "Frappe Stock Module", "Lets user add, update, and view all products and stock levels.")
    Component(orders, "Purchase Order Maker", "Frappe Buying Module", "Creates and tracks orders sent to suppliers.")
    Component(grn, "Goods Received Note", "Frappe Stock Entry", "Records when new products arrive at the warehouse.")
    Component(reports, "Report Generator", "Frappe Reports", "Makes accounting and sales reports for the user.")
    Component(ai_bridge, "AI Connector", "Python REST Client", "Talks to the AI Helper and shows its suggestions to the user for approval.")
}

Rel(user, login, "Logs in with username and password")
Rel(user, inventory, "Views and updates stock")
Rel(user, orders, "Creates purchase orders")
Rel(user, grn, "Records incoming goods")
Rel(user, reports, "Generates and views reports")
Rel(user, ai_bridge, "Reviews and approves AI suggestions")

Rel(inventory, db, "Reads and saves stock data")
Rel(orders, db, "Reads and saves order data")
Rel(grn, db, "Reads and saves receiving records")
Rel(reports, db, "Reads data to build reports")
Rel(ai_bridge, ai_module, "Sends stock data, gets back suggestions")
@enduml

@startuml
skinparam backgroundColor #FFFFFF
skinparam packageStyle rectangle
skinparam shadowing false
skinparam classAttributeIconSize 0

skinparam class {
    BackgroundColor #F8FAFC
    BorderColor #0284C7
    BorderThickness 1.5
    HeaderBackgroundColor #E0F2FE
    FontName "Helvetica"
    FontSize 11
    ArrowColor #0369A1
}

title Level 4 — Code / Class Diagram - RVTI Inventory & RBAC

package "inventory_app.auth" {
    class AuthModule {
        +register_user(full_name, email, password, role)
        +get_rvti_users()
        +set_user_role(email, role)
        +remove_user_role(email, role)
        +update_user_roles(email, roles)
        +is_rvti_admin(user)
    }
}

package "Frappe Identity" {
    class User {
        +name: Email [PK]
        +full_name: String
        +roles: List<HasRole>
        +add_roles(*roles)
    }

    class Role {
        +name: RoleName [PK]
        +desk_access: Int
        +is_custom: Int
    }

    class HasRole {
        +parent: User [FK]
        +role: Role [FK]
    }
}

package "rvti_inventory_app" {
    class RVTIItem {
        +item_code: String [PK]
        +item_name: String
        +category: Select
        +unit_price: Currency
        +warehouse: RVTIWarehouse
    }

    class RVTIWarehouse {
        +warehouse_name: String [PK]
        +location: String
    }

    class RVTIStockEntry {
        +name: String [PK]
        +entry_type: Select
        +posting_date: Date
        +items: List<RVTIStockEntryItem>
        +total_qty: Float
    }

    class RVTIStockEntryItem {
        +item: RVTIItem
        +qty: Float
        +from_warehouse: RVTIWarehouse
        +to_warehouse: RVTIWarehouse
    }
}

User "1" *-- "many" HasRole
Role "1" <-- "many" HasRole
AuthModule ..> User
AuthModule ..> Role

RVTIStockEntry "1" *-- "many" RVTIStockEntryItem
RVTIStockEntryItem --> RVTIItem
RVTIStockEntryItem --> RVTIWarehouse
RVTIItem --> RVTIWarehouse

@enduml



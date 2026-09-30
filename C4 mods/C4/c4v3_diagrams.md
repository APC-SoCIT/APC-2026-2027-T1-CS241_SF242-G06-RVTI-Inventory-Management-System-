level 1

@startuml
!include <C4Context>

title System Context Diagram - RVTI Inventory Management System v3

Person(purchasing, "Head of Purchasing / RVTI Admin", "Monitors warehouse stock levels, reviews AI-generated purchasing recommendations, creates supplier purchase orders, and manages product catalog.")
Person(warehouse, "Warehousing Officer / RVTI Employee", "Receives physical deliveries at warehouse dock, records Goods Received Notes (GRN) via Stock Entry, and performs stock movements.")

System(ims, "RVTI Inventory Management System", "Frappe-based enterprise inventory and supply management system with role-based access control (RBAC), multi-role workflows, and AI-assisted stock reordering.")

System_Ext(supplier, "Supplier", "External vendor that fulfills purchase orders and delivers merchandise to RVTI warehouses.")
System_Ext(customer, "Customer", "External client or commercial buyer purchasing products from RVTI.")

Rel(purchasing, ims, "Manages inventory catalog, issues purchase orders, and approves AI recommendations", "HTTPS")
Rel(warehouse, ims, "Logs goods received (GRN), warehouse movements, and stock reconciliations", "HTTPS")
Rel(ims, supplier, "Transmits purchase orders and tracks fulfillment", "HTTPS / Email")
Rel(supplier, warehouse, "Delivers physical goods and shipment documentation to warehouse")
Rel(ims, customer, "Maintains customer records and fulfillment status", "HTTPS")

@enduml


level 2

@startuml
!include <C4Container>

title Container Diagram - RVTI Inventory Management System v3

Person(purchasing, "Head of Purchasing / RVTI Admin", "Manages purchasing, catalog, and reviews AI stock recommendations.")
Person(warehouse, "Warehousing Officer / RVTI Employee", "Performs stock intake, GRN recording, and warehouse transfers.")

System_Boundary(ims, "RVTI Inventory Management System (Docker Environment)") {
    Container(web, "Web Application", "Frappe Framework / Python / JS", "Delivers custom responsive UI (Auth, Desk Workspace) and core business logic for inventory, purchasing, and RBAC.")
    Container(ai_service, "AI Recommendation Service", "Python Service", "Analyzes inventory velocity, safety thresholds, and lead times to calculate optimal reorder quantities.")
    Container(cache, "Cache & Broker", "Redis", "Maintains session cache, real-time events, and background task queues.")
    Container(worker, "Background Worker", "Frappe RQ Worker", "Executes asynchronous batch jobs, stock recomputations, and scheduled audit tasks.")
    ContainerDb(db, "Database", "MariaDB", "Persists system users, roles, items, warehouses, stock entries, suppliers, and audit logs.")
}

Rel(purchasing, web, "Accesses desk, reviews AI recommendations, manages purchase orders", "HTTPS")
Rel(warehouse, web, "Records GRN, updates warehouse stocks", "HTTPS")

Rel(web, db, "Reads and writes transactional and master data", "SQL / TCP 3306")
Rel(web, cache, "Stores session state and enqueues background jobs", "Redis Protocol / TCP 6379")
Rel(cache, worker, "Dispatches scheduled tasks and background workers", "TCP 6379")
Rel(worker, db, "Updates aggregated reports and ledger records", "SQL")
Rel(web, ai_service, "Transmits stock levels; receives automated reorder suggestions", "REST / HTTP")
Rel(ai_service, db, "Queries historical stock consumption and lead times", "SQL / REST")

@enduml


level 3

@startuml
!include <C4Component>

title Component Diagram - Inside the Web Application (Frappe Framework) v3

Person(purchasing, "Head of Purchasing / RVTI Admin", "Primary procurement and administrative user.")
Person(warehouse, "Warehousing Officer / RVTI Employee", "Primary warehouse and stock entry user.")

ContainerDb(db, "Database", "MariaDB", "Relational persistence for inventory, users, roles, suppliers, and stock entries.")
Container(ai_service, "AI Recommendation Service", "Python", "Analyzes stock levels and provides reorder suggestions.")

Container_Boundary(web, "Web Application (Frappe Framework & inventory_app)") {

    Component(auth, "Authentication & RBAC Module", "Frappe Auth / auth.py", "Manages custom login, user registration, session security, audit trails (on_login/logout), and assigns roles (RVTI Admin / RVTI Employee).")

    Component(catalog, "Inventory & Catalog Manager", "rvti_item & rvti_warehouse", "Maintains product master records, SKU classifications, unit of measures (UOM), and multi-warehouse bin balances.")

    Component(grn, "Goods Received & Stock Entry (GRN)", "rvti_stock_entry & rvti_stock_entry_item", "Records incoming shipments from suppliers, validates quantities against dock receiving, and posts inventory movements.")

    Component(procurement, "Purchasing & Supplier Manager", "rvti_supplier & Purchase Orders", "Maintains supplier master profiles, contact terms, and manages outgoing purchase orders.")

    Component(sales, "Customer & Sales Module", "rvti_customer", "Tracks registered clients, sales channels, and customer-specific supply requirements.")

    Component(ai_bridge, "AI Connector & Review Queue", "inventory_app.ai & REST Client", "Monitors stock below threshold, queries AI Service for reorder forecasts, and queues recommendations for human review and approval.")

    Component(reports, "Reporting & Analytics Engine", "Frappe Reports", "Generates real-time stock balance sheets, valuation reports, and audit logs on demand.")
}

Rel(purchasing, auth, "Signs in, manages role authorizations", "HTTPS")
Rel(warehouse, auth, "Signs in with RVTI Employee credentials", "HTTPS")

Rel(purchasing, catalog, "Maintains product catalog and pricing", "HTTPS")
Rel(purchasing, procurement, "Creates and issues supplier orders", "HTTPS")
Rel(purchasing, ai_bridge, "Reviews and approves AI reorder recommendations", "HTTPS")
Rel(purchasing, reports, "Generates inventory valuation & procurement reports", "HTTPS")

Rel(warehouse, grn, "Logs goods received (GRN) and warehouse stock adjustments", "HTTPS")
Rel(warehouse, catalog, "Checks real-time item availability and warehouse locations", "HTTPS")

Rel(auth, db, "Validates credentials and session tokens", "SQL")
Rel(catalog, db, "Reads and updates item and warehouse records", "SQL")
Rel(grn, db, "Posts stock ledger entries and updates quantities", "SQL")
Rel(procurement, db, "Saves supplier profiles and order transactions", "SQL")
Rel(sales, db, "Stores customer profile records", "SQL")
Rel(reports, db, "Queries stock ledger and transactional data", "SQL")

Rel(ai_bridge, db, "Extracts current stock and minimum threshold parameters", "SQL")
Rel(ai_bridge, ai_service, "Submits stock data; retrieves reorder quantity recommendations", "REST / HTTP")

@enduml


level 4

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
    AttributeFontColor #334155
    AttributeFontSize 10
}

skinparam package {
    BackgroundColor #F8FAFC
    BorderColor #64748B
    FontName "Helvetica"
    FontStyle bold
}

title Code Diagram (Level 4) - RVTI Inventory & RBAC Object Architecture v3

package "inventory_app.auth (Authentication & Role Management)" {
    class AuthController <<Module>> {
        +on_login(login_manager)
        +on_logout()
        +register_user(full_name, email, password, role="RVTI Employee"): dict
        +get_rvti_users(): dict
        +set_user_role(email, role): dict
        +remove_user_role(email, role): dict
        +update_user_roles(email, roles): dict
        +is_rvti_admin(user=None): bool
    }

    class RoleManagerPage <<Web Controller>> {
        +get_context(context): dict
    }
}

package "Frappe Core Identity & Security" {
    class User <<DocType>> {
        +name: String [PK: Email]
        +first_name: String
        +full_name: String
        +enabled: Int
        +user_type: String ("System User")
        +roles: List<HasRole>
        +add_roles(*roles)
        +save(ignore_permissions)
    }

    class Role <<DocType>> {
        +name: String [PK: Role Name]
        +role_name: String
        +desk_access: Int
        +is_custom: Int
    }

    class HasRole <<Child DocType>> {
        +parent: String [FK -> User.name]
        +role: String [FK -> Role.name]
    }
}

package "rvti_inventory_app.doctype (Catalog & Warehouse)" {
    class RVTIItem <<DocType>> {
        +item_code: String [PK]
        +item_name: String
        +category: Select [Aggregates, Fluids, Synthetic, Other]
        +sku: String
        +unit: Select [kg, m3, L, pcs, bags, tons]
        +unit_price: Currency
        +warehouse: Link -> RVTIWarehouse
        +description: Text
    }

    class RVTIWarehouse <<DocType>> {
        +warehouse_name: String [PK]
        +warehouse_type: Select [Stores, Quarantine, Transit]
        +location: String
    }

    class RVTISupplier <<DocType>> {
        +supplier_name: String [PK]
        +supplier_type: Select
        +contact_email: String
        +phone: String
    }

    class RVTICustomer <<DocType>> {
        +customer_name: String [PK]
        +customer_type: Select
        +contact_email: String
        +phone: String
    }
}

package "rvti_inventory_app.doctype.rvti_stock_entry (Stock Movements & GRN)" {
    class RVTIStockEntry <<DocType>> {
        +name: String [PK: Series RVTI-SE-YYYY-####]
        +entry_type: Select [Receipt, Dispatch, Transfer, Adjustment]
        +posting_date: Date
        +supplier: Link -> RVTISupplier
        +customer: Link -> RVTICustomer
        +reference_doc: String
        +items: List<RVTIStockEntryItem>
        +total_qty: Float
        +total_value: Currency
        +validate()
        +on_submit()
        +on_cancel()
    }

    class RVTIStockEntryItem <<Child DocType>> {
        +parent: String [FK -> RVTIStockEntry.name]
        +item: Link -> RVTIItem
        +item_name: String
        +qty: Float
        +unit: String
        +from_warehouse: Link -> RVTIWarehouse
        +to_warehouse: Link -> RVTIWarehouse
        +unit_price: Currency
        +total_value: Currency
    }
}

' Relationships & Associations
RoleManagerPage ..> AuthController : "invokes API / context"
AuthController ..> User : "manages & audits"
AuthController ..> Role : "queries & verifies"
AuthController ..> HasRole : "assigns / removes"

User "1" *-- "0..*" HasRole : "has assigned roles"
Role "1" <-- "0..*" HasRole : "references definition"

RVTIStockEntry "1" *-- "1..*" RVTIStockEntryItem : "contains items"
RVTIStockEntryItem "0..*" --> "1" RVTIItem : "specifies product"
RVTIStockEntryItem "0..*" --> "0..1" RVTIWarehouse : "from_warehouse"
RVTIStockEntryItem "0..*" --> "0..1" RVTIWarehouse : "to_warehouse"

RVTIStockEntry "0..*" --> "0..1" RVTISupplier : "received from (Receipt)"
RVTIStockEntry "0..*" --> "0..1" RVTICustomer : "dispatched to (Dispatch)"
RVTIItem "0..*" --> "0..1" RVTIWarehouse : "default storage"

@enduml


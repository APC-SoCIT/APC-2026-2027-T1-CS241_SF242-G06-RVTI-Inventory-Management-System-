# C4 Architecture Diagrams – RVTI Inventory Management System (v5)

> **Diagram Version:** v5 (Current)  
> **Framework:** C4 Model by Simon Brown (Context, Containers, Components, **Code**)  
> **Format:** **PlantUML (`.puml`)** — directly compatible with draw.io, VS Code PlantUML, and GitHub Markdown  
> **Traceability:** Aligned with Current Swimlane Diagrams (01–06) & Latest Code Commits

---

## What Changed in Version 5 (Key Architectural Refinements)

1. **Level 4 is Now the Correct C4 Code Diagram:**
   - Level 4 now uses **PlantUML Class Diagram** syntax (`@startuml` + `class` / `abstract class`) to display the actual Python code structure inside the Web Application Container.
   - Shows all RVTI DocType classes (`RVTIItem`, `RVTIWarehouse`, `RVTISupplier`, `RVTICustomer`, `RVTIStockEntry`, `RVTIStockEntryItem`), their fields, and the `AuthModule` with all API functions.
   - Inheritance from `frappe.model.document.Document` is explicitly shown, as is the composition (`RVTIStockEntry` ➜ `RVTIStockEntryItem`) and foreign-key associations.
   - **Corrects the previous version** which incorrectly used `!include <C4/C4_Deployment>` for a Deployment View instead of the required Code-level class diagram.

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
**Rendered Image:** [`c4v5_level1.png`](c4v5_level1.png)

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
**Rendered Image:** [`c4v5_level2.png`](c4v5_level2.png)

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
**Rendered Image:** [`c4v5_level3.png`](c4v5_level3.png)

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

## Level 4 — Code Diagram (Class-Level Design)
**Rendered Image:** [`c4v5_level4.png`](c4v5_level4.png)

![Level 4 — Code Diagram](c4v5_level4.png)

Level 4 is the **Code Diagram** — it zooms into the internal Python classes and functions of the **Web Application Container**, showing the actual class definitions, attributes, methods, and relationships that implement the RVTI Inventory Management System. All classes are sourced directly from the live codebase under `inventory_app/inventory_app/`.

### 📐 Plain-English Explanation (Code-Level Architecture)
1. **`Document` (Frappe Base Class):** All RVTI DocType classes inherit from `frappe.model.document.Document`, which provides ORM capabilities (`insert()`, `save()`, `delete()`, `reload()`) and DB access (`frappe.db`).
2. **`RVTIItem`:** Represents a tire/material in the catalog. Holds `item_code`, `item_name`, `category`, `sku`, `unit`, `unit_price`, `current_stock`, `reorder_level`, `status`, and a foreign-key link to `RVTIWarehouse`.
3. **`RVTIWarehouse`:** Represents a physical storage location. Holds `warehouse_name`, `location`, `capacity`, and `capacity_unit`.
4. **`RVTISupplier`:** Represents a vendor. Holds `supplier_name`, `contact_person`, `email`, `phone`, `address`, `payment_terms`, and `tax_id`.
5. **`RVTICustomer`:** Represents a buyer. Holds `customer_name`, `contact_person`, `email`, `phone`, `billing_address`, `shipping_address`, and `notes`.
6. **`RVTIStockEntry`:** Represents an inventory movement (Receipt / Dispatch / Transfer / Adjustment). Links to `RVTISupplier` and `RVTICustomer` conditionally, and holds a child table of `RVTIStockEntryItem` rows.
7. **`RVTIStockEntryItem`:** Child table row inside `RVTIStockEntry`. Links to `RVTIItem` and `RVTIWarehouse` (from/to), carrying `qty`, `unit_price`, and `total_value`.
8. **`AuthModule` (auth.py):** A module-level service (not a class) containing whitelisted API functions: `register_user()`, `get_rvti_users()`, `set_user_role()`, `update_user_roles()`, `remove_user_role()`, `delete_user()`, `is_rvti_admin()`, `on_login()`, `on_logout()`, and `get_csrf()`.

```plantuml
@startuml c4v5_level4
!theme plain
skinparam classAttributeIconSize 0
skinparam classFontSize 13
skinparam classFontStyle bold
skinparam classBackgroundColor #dae8fc
skinparam classBorderColor #6c8ebf
skinparam classHeaderBackgroundColor #6c8ebf
skinparam classHeaderFontColor #ffffff
skinparam arrowColor #444444
skinparam ArrowFontSize 11
skinparam linetype ortho

title C4 Level 4 — Code Diagram\nWeb Application Container (inventory_app / Python)

package "frappe.model" <<Framework>> {
    abstract class Document {
        +name : str
        +owner : str
        +creation : datetime
        +modified : datetime
        +modified_by : str
        --
        +insert(ignore_permissions) : void
        +save(ignore_permissions) : void
        +delete() : void
        +reload() : void
        +append(field, row) : void
        +get_doc(doctype, name) : Document
    }
}

package "rvti_inventory_app.doctype" <<Module>> {

    class RVTIItem {
        +item_code : str  <<PK, unique>>
        +item_name : str
        +category : str  <<Aggregates|Fluids|Synthetic|Other>>
        +sku : str
        +unit : str  <<kg|m³|L|pcs|bags|tons>>
        +unit_price : float  <<Currency>>
        +current_stock : float
        +reorder_level : float
        +status : str  <<In Stock|Low Stock|Out of Stock|In Transit>>
        +description : str
        +warehouse : str  <<FK → RVTIWarehouse>>
    }

    class RVTIWarehouse {
        +warehouse_name : str  <<PK>>
        +location : str
        +capacity : float
        +capacity_unit : str  <<m³|tons|pcs|bags>>
    }

    class RVTISupplier {
        +supplier_name : str  <<PK>>
        +contact_person : str
        +email : str
        +phone : str
        +address : str
        +payment_terms : str  <<COD|15|30|45|60 Days>>
        +tax_id : str
    }

    class RVTICustomer {
        +customer_name : str  <<PK>>
        +contact_person : str
        +email : str
        +phone : str
        +billing_address : str
        +shipping_address : str
        +notes : str
    }

    class RVTIStockEntry {
        +naming_series : str
        +entry_type : str  <<Receipt|Dispatch|Transfer|Adjustment>>
        +posting_date : date
        +supplier : str  <<FK → RVTISupplier, shown on Receipt>>
        +customer : str  <<FK → RVTICustomer, shown on Dispatch>>
        +reference_doc : str
        +total_qty : float  <<read-only>>
        +total_value : float  <<read-only>>
        +status : str  <<Draft|Submitted|Cancelled>>
        +remarks : str
        +items : list  <<Table: RVTIStockEntryItem>>
    }

    class RVTIStockEntryItem {
        +item : str  <<FK → RVTIItem>>
        +item_name : str  <<fetched from RVTIItem>>
        +qty : float
        +unit : str  <<fetched from RVTIItem>>
        +from_warehouse : str  <<FK → RVTIWarehouse>>
        +to_warehouse : str  <<FK → RVTIWarehouse>>
        +unit_price : float  <<fetched from RVTIItem>>
        +total_value : float  <<read-only>>
    }
}

package "inventory_app" <<Module>> {
    class AuthModule <<module: auth.py>> {
        --
        +on_login(login_manager) : void
        +on_logout() : void
        +get_csrf() : str  <<whitelist, allow_guest>>
        +register_user(full_name, email, password, role) : dict  <<whitelist, allow_guest>>
        +is_rvti_admin(user) : bool
        +get_rvti_users() : dict  <<whitelist>>
        +set_user_role(email, role) : dict  <<whitelist>>
        +remove_user_role(email, role) : dict  <<whitelist>>
        +update_user_roles(email, roles) : dict  <<whitelist>>
        +delete_user(email) : dict  <<whitelist>>
    }
}

' Inheritance from Frappe Document base class
Document <|-- RVTIItem
Document <|-- RVTIWarehouse
Document <|-- RVTISupplier
Document <|-- RVTICustomer
Document <|-- RVTIStockEntry
Document <|-- RVTIStockEntryItem

' Associations (foreign-key style relationships)
RVTIItem "*" --> "1" RVTIWarehouse : stored in >
RVTIStockEntry "*" --> "0..1" RVTISupplier : received from >
RVTIStockEntry "*" --> "0..1" RVTICustomer : dispatched to >
RVTIStockEntry "1" *-- "1..*" RVTIStockEntryItem : contains >
RVTIStockEntryItem "*" --> "1" RVTIItem : references >
RVTIStockEntryItem "*" --> "0..1" RVTIWarehouse : from_warehouse >
RVTIStockEntryItem "*" --> "0..1" RVTIWarehouse : to_warehouse >

' AuthModule uses Frappe User API
AuthModule ..> Document : uses frappe.get_doc(User) >

@enduml
```

---

## Actor–Module & Swimlane Traceability Matrix

| Swimlane ID & Process | Primary Actor | C4 Level 3 Component | C4 Level 4 Code Class |
|:---|:---|:---|:---|
| **01. Manage Users** | System Administrator | User Management & Auth Module | `AuthModule` — `register_user()`, `set_user_role()`, `delete_user()` |
| **02. Acknowledge GRN** | Warehousing Officer | Goods Receipt Note (GRN) Module | `RVTIStockEntry` (entry_type = Receipt) + `RVTIStockEntryItem` |
| **03. Manage Inventory** | Head of Purchasing / Warehousing | Inventory Management Module | `RVTIItem`, `RVTIWarehouse` |
| **04. Create Purchase Order** | Head of Purchasing | Purchase Order Module + AI Connector | `RVTIStockEntry` (entry_type = Receipt) + `RVTISupplier` |
| **05. Generate Sales Invoice** | Head of Sales | Sales Invoicing Module | `RVTIStockEntry` (entry_type = Dispatch) + `RVTICustomer` + `RVTIItem` |
| **06. Manage Reports** | Head of Accounting | Reporting & Valuation Module | `RVTIItem` (current_stock, unit_price), `RVTIStockEntry`, `RVTIStockEntryItem` |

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
| [`MD_c4v5_diagrams.md`](MD_c4v5_diagrams.md) | Markdown | Architecture specification with embedded PlantUML sources |
| [`c4v5_level1.png`](c4v5_level1.png) | PNG Image | Level 1: System Context Diagram |
| [`c4v5_level2.png`](c4v5_level2.png) | PNG Image | Level 2: Container Diagram |
| [`c4v5_level3.png`](c4v5_level3.png) | PNG Image | Level 3: Component Diagram |
| [`c4v5_level4.png`](c4v5_level4.png) | PNG Image | Level 4: Code Diagram (UML Class Diagram — Python classes & `auth.py` functions) |

---

## Detailed Level 4 Code & Defense Breakdown

### 1. Class Hierarchy

All RVTI DocType classes inherit from **`frappe.model.document.Document`**, the Frappe ORM base class. This gives every class built-in `insert()`, `save()`, `delete()`, and `reload()` methods for database persistence.

| Class | File | Role |
| :--- | :--- | :--- |
| `RVTIItem` | `doctype/rvti_item/rvti_item.py` | Tire/material catalog entry |
| `RVTIWarehouse` | `doctype/rvti_warehouse/rvti_warehouse.py` | Physical storage location |
| `RVTISupplier` | `doctype/rvti_supplier/rvti_supplier.py` | Vendor / procurement partner |
| `RVTICustomer` | `doctype/rvti_customer/rvti_customer.py` | Buyer / sales partner |
| `RVTIStockEntry` | `doctype/rvti_stock_entry/rvti_stock_entry.py` | Inventory movement (parent) |
| `RVTIStockEntryItem` | `doctype/rvti_stock_entry_item/` | Line-item row inside a stock entry |
| `AuthModule` | `auth.py` | Module-level API functions for user management |

---

### 2. Key Relationships

* **Composition:** `RVTIStockEntry` *has many* `RVTIStockEntryItem` rows (child table). If the entry is deleted, all items are deleted too.
* **Association:** `RVTIItem` links to one `RVTIWarehouse` (where it is stored).
* **Conditional Links:** `RVTIStockEntry.supplier` is only filled on `entry_type = Receipt`; `customer` is only filled on `entry_type = Dispatch`.
* **Fetch Fields:** `RVTIStockEntryItem.item_name`, `unit`, and `unit_price` are automatically fetched from the linked `RVTIItem` — no manual entry needed.

---

### 3. Key Points to Highlight in Your Defense
* **C4 Level 4 = Code Diagram:** This level zooms into the *source code* structure (classes, attributes, methods, relationships), not infrastructure.
* **Real Classes:** All classes shown exist verbatim in `inventory_app/inventory_app/rvti_inventory_app/doctype/`.
* **AuthModule:** `auth.py` is not a class but a Python module exposing whitelisted REST API functions for user management (login, registration, RBAC, deletion).
* **Inheritance from `Document`:** Frappe's `Document` ORM base class provides all CRUD methods, meaning the subclasses themselves only need to declare fields (and optionally override lifecycle hooks like `before_save` or `on_submit`).


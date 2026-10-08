# RVTI Inventory Management System
## C4 Architecture Diagrams — Presentation & Defense Script

> **Diagram Version:** v5 (Current)  
> **Framework:** C4 Model by Simon Brown (Context, Containers, Components, **Code**)  
> **Reference Files:** `docs/MSYADD1/C4/CURRENT_c4v5_diagrams/c4v5_level1.puml` through `c4v5_level4.puml`  
> **Diagram Format:** PlantUML Architecture-as-Code (draw.io compatible)

---

## What is the C4 Model? *(Speaker Primer — say this before showing diagrams)*

> *"Before we walk through our system architecture, let us first explain the C4 Model we used to document it.*
>
> *The **C4 Model**, created by Simon Brown, is a hierarchical framework for visualizing software architecture using four progressively detailed levels: **Context, Containers, Components, and Code**. Think of it like zooming into Google Maps — you start at the country level, then zoom into the city, then the street, and finally inspect the building blueprint.*
>
> *For the RVTI Inventory Management System, we present all four levels. We are currently on **version 5** of our C4 documentation. Version 5 reflects our latest codebase commits — including our new dynamic role dashboard, custom Frappe DocTypes, and authentication controllers — and ensures that **Level 4 strictly presents the authentic C4 Code Diagram**, detailing our Document Object Model and class architecture."*

---

## Level 1 — System Context Diagram
**Diagram Reference:** `c4v5_level1.puml`

### 🎙️ Presentation Script

> **[Visual Cue: Display Level 1 — System Context Diagram]**
>
> *"We begin at the highest level of abstraction — the **System Context Diagram**.*
>
> *This diagram answers one fundamental question: **Who interacts with the RVTI system, and how?** We intentionally do not show internal implementation details here; this is purely about people and systems.*
>
> **[Point to the Actor boxes at the top]**
>
> *We have five internal human actors — all RVTI employees accessing the system via standard web browsers over secure **HTTPS**:*
>
> - *The **Head of Purchasing** manages the procurement lifecycle: drafting purchase orders, updating supplier catalog prices, and reviewing AI purchasing recommendations.*
> - *The **Warehousing Officer** handles physical dock receiving, reconciles shipments against POs, acknowledges Goods Receipt Notes (GRN), and tracks real-time stock movements.*
> - *The **Head of Sales** inspects stock availability in real time, coordinates orders, and generates Sales Invoices for customer fulfillment.*
> - *The **Head of Accounting** accesses inventory valuation reports, audits stock ledgers, and ensures compliance with Philippine Accounting Standard 2 (**PAS 2**).*
> - *And the **System Administrator** manages user accounts, configures role-based access control (RBAC), and handles credential provisioning.*
>
> **[Point to the central blue RVTI System box]**
>
> *At the center is the **RVTI Inventory Management System** itself — built as a custom application on Frappe Framework v15, featuring a dynamic role dashboard, automated stock tracking, duplicate purchase order detection, and Human-in-the-Loop AI recommendations.*
>
> **[Point to the two External entities at the bottom]**
>
> *We have two external parties interacting through standardized channels:*
> - *The **Supplier**, who receives purchase orders via outbound Email/PDF.*
> - *The **Customer**, who receives generated sales invoices upon order fulfillment.*
>
> *Neither external party has direct login access into our internal system, enforcing clear operational and security boundaries."*

### 💡 Defense Highlights
- **100% Traceability to Swimlanes:** All five roles directly map to our 6 active Swimlane diagrams (Manage Users, Acknowledge GRN, Manage Inventory, Create PO, Generate Sales Invoice, Manage Reports).
- **Security Boundary:** External entities (Suppliers and Customers) never access internal endpoints; they only receive outbound documents (Email/PDF).
- **HTTPS Transport:** Uniform secure browser communication across all internal workstations on Port 8000.

---

## Level 2 — Container Diagram
**Diagram Reference:** `c4v5_level2.puml`

### 🎙️ Presentation Script

> **[Visual Cue: Display Level 2 — Container Diagram]**
>
> *"Zooming in one level deeper, the **Container Diagram** opens the black box of the RVTI system and displays its major **deployable units**.*
>
> **[Trace the dashed boundary box labeled 'RVTI Inventory Management System Boundary']**
>
> *Everything inside this dashed boundary represents our containerized stack running in Docker on our Linux server. All internal users connect from outside through their web browser over HTTPS into the first container.*
>
> **[Point to Web Application]**
>
> *The **Web Application** — built on **Frappe Framework v15 / Python / JS** — is the entry point. It hosts our new dynamic role dashboard, collapsible sidebar navigation, REST/RPC endpoints, and custom business logic. This is the only container that exposes Port 8000 to end users.*
>
> **[Point to AI Service]**
>
> *Operating alongside it is the **AI Service** — a standalone **Python FastAPI** microservice. The Web Application communicates with it over internal REST/HTTP calls to evaluate stock velocity, detect duplicate purchase orders, and generate reorder recommendations. It runs in its own container so compute-intensive AI operations never freeze the core web UI.*
>
> **[Point to Redis and Background Worker]**
>
> *On the supporting side, we have an asynchronous queue and caching architecture:*
> - ***Redis 7** provides high-speed in-memory caching for user sessions and CSRF tokens, while managing background task message queues.*
> - *The **Background Worker** — a Frappe Worker process — pulls queued jobs from Redis over TCP to handle scheduled report compilation and email dispatches asynchronously.*
>
> **[Point to MariaDB Database at the bottom]**
>
> *At the foundation is **MariaDB 10.6**, our relational database. All containers that require persistent data communicate with MariaDB over the internal Docker network. It stores our user accounts, role permissions, custom DocTypes, transaction entries, and audit logs with `utf8mb4` multilingual encoding.*
>
> *In summary, Level 2 establishes our **loosely coupled, containerized microservice architecture**."*

### 💡 Defense Highlights
- **Decoupled AI Engine:** The AI Service is container-isolated; updates to machine learning models or heuristics require zero downtime for the main Frappe ERP application.
- **Non-blocking Asynchronous Tasks:** Redis and Frappe Worker prevent heavy database aggregation (such as PAS 2 financial valuations) from degrading web response times.
- **Internal Network Isolation:** Only Port 8000 is published; MariaDB (3306), Redis (6379), and AI Service (8001) are isolated within Docker.

---

## Level 3 — Component Diagram
**Diagram Reference:** `c4v5_level3.puml`

### 🎙️ Presentation Script

> **[Visual Cue: Display Level 3 — Component Diagram]**
>
> *"Level 3 zooms inside the **Web Application container** to reveal its internal modular software components.*
>
> **[Point to the Dynamic Role Dashboard & Sidebar Shell at the top of the container]**
>
> *First, at the presentation layer, is the **Dynamic Role Dashboard & Sidebar Shell** (`role_manager.html`, `app.js`, `ui.js`). This implements our latest frontend enhancements: a collapsible sidebar drawer, a dynamic role switcher, and client-side view routing that loads the exact workspace needed for each user.*
>
> **[Walk through the 7 backend modules]**
>
> *Beneath the UI shell sit seven specialized functional components:*
>
> 1. *The **User & Access Control Module** (`auth.py`), which manages registration, authentication hooks (`on_login`/`on_logout`), user directory queries, and RBAC role assignments with CSRF validation.*
> 2. *The **Inventory & Warehouse Module** (`RVTIItem`, `RVTIWarehouse`, `views-inventory.js`), which maintains the item catalog, standard rates, stock thresholds, and multi-bin warehouse balances.*
> 3. *The **Procurement & PO Module** (`RVTISupplier`, `views-orders.js`), which handles purchase order authoring, supplier assignment, and automated duplicate PO checks.*
> 4. *The **Receiving & GRN Module** (`RVTIStockEntry` - Material Receipt), which handles dock receiving, cross-checks items against POs, and records GRN acknowledgments to increment stock ledgers.*
> 5. *The **Sales Invoicing Module** (`RVTICustomer`, `views-sales-reports.js`), which issues customer sales invoices, verifies real-time item availability, and decrements stock.*
> 6. *The **Stock Analysis & Reporting Module** (`Frappe Reports`), which computes inventory valuation under **PAS 2 (Lower of Cost and Net Realizable Value)** and tracks slow-moving stock.*
> 7. *And the **AI Assistant Connector (HITL)** (`Python REST Client`), which bridges our web app to the external AI Service container. It submits stock and PO data and receives recommendations, presenting them for human-in-the-loop review.*
>
> *Every user role is strictly wired to only the components they are authorized to access, embedding security and role separation directly into the architecture."*

### 💡 Defense Highlights
- **Human-in-the-Loop (HITL) by Design:** The AI Connector does not automatically commit POs; it returns recommendation payloads to the UI for human validation by the Head of Purchasing.
- **Strict Role Separation:** The Head of Sales accesses the Sales Invoicing and Stock Availability components, but has zero write access to purchasing or cost valuation modules.
- **Auditable Stock Ledger:** All goods movements (receipts, issues, transfers) route through `RVTIStockEntry` to maintain an immutable audit trail.

---

## Level 4 — Code Diagram (Class & Document Object Model)
**Diagram Reference:** `c4v5_level4.puml`

### 🎙️ Presentation Script

> **[Visual Cue: Display Level 4 — Code Diagram]**
>
> *"Finally, Level 4 represents the authentic 4th 'C' of Simon Brown's C4 model: **the CODE layer**.*
>
> *To make our backend architecture crystal clear, we have organized our Python classes and Frappe DocTypes into **four simple, intuitive clusters** — just like running a real-world store:*
>
> **[Point to Cluster 1: The Building Block at the top]**
>
> *1. **The Building Block (`frappe.model.document.Document`)**: This is the framework foundation. Every single record in our system inherits from this base class, giving it automatic ID codes, timestamps, and two vital safety rules: `validate()` to check for errors before saving, and `on_submit()` to lock receipts so no one can secretly alter historical data.*
>
> **[Point to Cluster 2: The Master Cards on the middle left]**
>
> *2. **The Master Cards (What We Keep Track Of)**: These represent our core business assets:*
> - *The **Product Card (`RVTIItem`)** remembers item codes, costs, and selling prices. It also runs `check_reorder_level()` to warn us when stock is low, and `calculate_pas2_valuation()` to calculate legal accounting value under PAS 2.*
> - *The **Supplier Profile (`RVTISupplier`)** tracks who we buy goods from.*
> - *The **Customer Profile (`RVTICustomer`)** tracks who buys goods from us.*
> - *And the **Warehouse Room (`RVTIWarehouse`)** keeps track of which shelves and rooms hold our physical products.*
>
> **[Point to Cluster 3: The Activity Records on the middle right]**
>
> *3. **The Activity Records (What Actually Happens)**: Whenever physical items move in or out, a digital paper trail is created:*
> - *The **Stock Movement Slip (`RVTIStockEntry`)** is the master transaction document for Goods Received (GRN), items sold, or stock transfers. When dock shipments arrive, the warehouse officer runs `acknowledge_grn()` and `post_to_stock_ledger()`.*
> - *Each slip contains **Slip Row Items (`RVTIStockEntryItem`)**, itemizing exactly which product moved, how many pieces, at what price, and to which shelf.*
>
> **[Point to Cluster 4: The System Helpers at the bottom]**
>
> *4. **The System Helpers (Security & Smart Intelligence)**: Working behind the scenes:*
> - *Our **Security Gatekeeper (`auth.py`)** verifies employee logins, manages user accounts, and assigns permissions.*
> - *And our **AI Smart Assistant (`AIAssistantConnector`)** acts as a friendly co-pilot — running `detect_duplicate_po()` to stop duplicate orders before money is spent, and predicting when to restock.*
>
> *As you can see, Level 4 translates our high-level architecture into clean, organized, object-oriented code that is easy to understand, easy to maintain, and completely audit-safe."*

### 💡 Defense Highlights
- **Compliance with C4 Model Standard:** Simon Brown explicitly defines Level 4 as **Code** (Class diagrams / interfaces / models). Presenting this demonstrates rigorous academic adherence over generic diagrams.
- **Frappe Document Lifecycle:** Custom DocTypes use Frappe's transactional hooks (`validate` and `on_submit`), guaranteeing that stock ledgers and financial balances can never be corrupted by partial writes.
- **PAS 2 Valuation Logic in Code:** The `RVTIItem` model directly includes `net_realizable_value` and `calculate_pas2_valuation()`, embedding Philippine accounting standards into code logic.

---

## Full C4 Summary & Swimlane Traceability Matrix

| Swimlane Business Process | Level 1 Actor | Level 2 Container | Level 3 Component | Level 4 Code Entities |
|:---|:---|:---|:---|:---|
| **01. Manage Users** | System Administrator | Web App | User & Access Control Module | `RVTIAuthManager`, `User`, `Role` |
| **02. Acknowledge GRN** | Warehousing Officer | Web App & MariaDB | Receiving & GRN Module | `RVTIStockEntry` (Receipt), `RVTIStockEntryItem`, `RVTIWarehouse` |
| **03. Manage Inventory** | Head of Purchasing / Warehousing | Web App & MariaDB | Inventory & Warehouse Module | `RVTIItem`, `RVTIWarehouse` |
| **04. Create Purchase Order** | Head of Purchasing | Web App & AI Service | Procurement & PO Module + AI Connector | `RVTIStockEntry`, `RVTISupplier`, `AIAssistantConnector` |
| **05. Generate Sales Invoice** | Head of Sales | Web App & MariaDB | Sales Invoicing Module | `RVTIStockEntry`, `RVTICustomer`, `RVTIItem` |
| **06. Manage Reports** | Head of Accounting | Web App & Background Worker | Stock Analysis & Reporting Module | `RVTIItem` (`calculate_pas2_valuation`), Stock Ledger |

---

## Anticipated Panel Questions & Defensible Answers

**Q1: Why does Level 4 show a Class Diagram instead of a Deployment Diagram?**
> *"Simon Brown’s canonical C4 model specification defines the 4 Cs as: **Context, Containers, Components, and Code**. While some teams substitute a Deployment Diagram at Level 4, the official Level 4 view is Code — illustrating the actual classes, interfaces, and Document Object Models that implement the components from Level 3. Our Level 4 Code diagram shows the exact Frappe DocTypes (`RVTIStockEntry`, `RVTIItem`), `auth.py` controller functions, and AI client methods in our repository. Infrastructure deployment is preserved as a supplementary architectural view."*

**Q2: How does your code architecture enforce PAS 2 compliance?**
> *"Under PAS 2, inventories must be measured at the lower of cost and net realizable value (NRV). In our Level 4 Code model, the `RVTIItem` DocType maintains both `valuation_rate` (cost) and `net_realizable_value`. The method `calculate_pas2_valuation()` computes `min(valuation_rate, net_realizable_value) * stock_qty`. When NRV drops below cost, the system flags the write-down for the Head of Accounting, ensuring financial compliance."*

**Q3: How is duplicate PO detection implemented across Levels 2, 3, and 4?**
> *"At Level 2, the AI Service is a microservice running on FastAPI. At Level 3, the Procurement Module delegates validation to the AI Assistant Connector component. At Level 4, `RVTIStockEntry.detect_duplicate_po()` invokes `AIAssistantConnector.detect_duplicate_po()` passing the supplier, line items, and quantities. If matching orders were submitted within a threshold window, a warning flag is surfaced on the UI before the Head of Purchasing commits the document."*

**Q4: Why use Graphviz (DOT) to generate the C4 diagrams?**
> *"Graphviz provides true **Diagrams-as-Code**. Unlike manual drawing tools (like Visio or Canva), Graphviz source files (`.dot`) are version-controlled alongside our code in Git. Any change to our data models, components, or actors is documented in code, peer-reviewed, and deterministically rendered, ensuring our documentation never drifts from our actual codebase."*

**Q5: How does your architecture handle user role changes dynamically?**
> *"In our recent commits, `auth.py` exposes `update_user_role()`, which modifies role bindings directly in MariaDB. On the frontend, `role_manager.html` provides a dynamic role switcher and collapsible sidebar navigation. When a role changes, Frappe refreshes permissions on the next request, instantly altering sidebar views and accessible endpoints without requiring a full system restart."*

---

## Speaker Closing Statement

> *"To conclude our architecture presentation: the RVTI Inventory Management System is structured across four rigorous, traceable layers.*
>
> *At the **Context level**, five departmental actors interact with a unified system with strict operational boundaries protecting against unauthorized external access.*
>
> *At the **Container level**, we maintain a modular microservice architecture combining a Frappe Web Application, an independent Python AI Service, Redis caching, an asynchronous worker, and MariaDB.*
>
> *At the **Component level**, seven modular business components map directly to our 6 Swimlane workflows and dynamic dashboard UI.*
>
> *And at the **Code level**, our custom Frappe DocTypes and Python controllers translate these architectural decisions into robust, maintainable, object-oriented software.*
>
> *Thank you, and we welcome your questions."*

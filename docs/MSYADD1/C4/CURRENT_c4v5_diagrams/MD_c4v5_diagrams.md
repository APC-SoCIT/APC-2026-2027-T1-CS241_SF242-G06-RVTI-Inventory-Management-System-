# C4 Architecture Diagrams – RVTI Inventory Management System (v5)

> **Diagram Version:** v5 (Current)  
> **Framework:** C4 Model by Simon Brown (Context, Containers, Components, **Code**)  
> **Diagram Format:** Graphviz (DOT) & High-Resolution PNG  
> **Traceability:** Aligned with Current Swimlane Diagrams (01–06) & Latest Code Commits

---

## What Changed in Version 5 (Key Architectural Refinements)

Version 5 introduces essential architectural upgrades based on our recent codebase commits and redefined swimlane workflows:

1. **Level 4 is Officially CODE:**
   - In strict accordance with Simon Brown's C4 model specification, **Level 4 represents Code** (Class Diagram / Document Object Model), zooming directly into the custom Frappe DocTypes (`RVTIStockEntry`, `RVTIStockEntryItem`, `RVTIItem`, `RVTISupplier`, `RVTICustomer`, `RVTIWarehouse`), authentication controllers (`auth.py`), and the AI service connector (`AIAssistantConnector`).
   - *(Note: Infrastructure & Docker container deployment details remain fully documented as a supplementary infrastructure view).*

2. **Integration of the Dynamic Role Dashboard & Sidebar UI:**
   - Reflects the latest commits adding the modern RVTI dashboard shell (`role_manager.html`, `public/rvti/`), featuring dynamic role switching, collapsible sidebar drawer navigation, and module view routing (`views-inventory.js`, `views-orders.js`, `views-sales-reports.js`).

3. **Alignment with 6 Redefined Swimlane Workflows:**
   - **01. Manage Users:** System Administrator manages user provisioning, credentials, and RBAC via `auth.py` (`register_user`, `get_rvti_users`, `update_user_role`).
   - **02. Acknowledge GRN:** Warehousing Officer physically receives supplier shipments, validates against PO, and creates/acknowledges Goods Receipt Notes (`RVTIStockEntry` with entry_type `"Material Receipt"`).
   - **03. Manage Inventory:** Head of Purchasing and Warehousing configure Item master catalog (`RVTIItem`), assign warehouses (`RVTIWarehouse`), and set reorder thresholds.
   - **04. Create Purchase Order:** Head of Purchasing drafts POs, verifies automated AI duplicate PO detection flags, and dispatches PO emails to Suppliers (`RVTISupplier`).
   - **05. Generate Sales Invoice:** Head of Sales verifies real-time stock availability, processes customer orders (`RVTICustomer`), and issues Sales Invoices.
   - **06. Manage Reports:** Head of Accounting generates inventory valuation compliant with **PAS 2 (Lower of Cost and Net Realizable Value)** and monitors slow/non-moving stock.

4. **Standardized on Graphviz (DOT):**
   - High-fidelity, reproducible architecture-as-code visualizations adhering to standard C4 styling (Person dark blue `#08427B`, Systems/Containers `#1168BD`, Components `#438DD5`, Databases cylinder `#2B78E4`, External `#999999`).

---

## Level 1 — System Context Diagram

The System Context diagram establishes the operational boundary of the RVTI system, mapping all internal human stakeholders and external entities communicating with the core platform.

![Level 1 – System Context](c4v5_level1.png)

### Architectural Summary
- **Internal Stakeholders (`Person`):** All 5 users (Purchasing, Warehousing, Sales, Accounting, System Admin) are internal employees accessing the platform through web browsers over HTTPS.
- **Central Core System:** The RVTI Inventory Management System (Frappe v15 custom app with dynamic role dashboard, automated stock tracking, and HITL AI assistant).
- **External Entities:** 
  - **Supplier:** External vendor receiving automated Purchase Orders via Email/PDF.
  - **Customer:** External client receiving Sales Invoices via Email/PDF upon sales fulfillment.

### Graphviz DOT Specification
```dot
digraph C4_Context {
    graph [rankdir=TB, splines=spline, bgcolor="#FFFFFF", fontname="Arial", fontsize=14, compound=true];
    node [shape=box, style="filled,rounded", fontname="Arial", fontsize=11, margin="0.25,0.18"];
    edge [fontname="Arial", fontsize=9, color="#666666", fontcolor="#333333", arrowsize=0.8];

    labelloc="t";
    label=<<table border="0" cellborder="0">
        <tr><td><font point-size="18"><b>System Context Diagram - RVTI Inventory Management System (v5)</b></font></td></tr>
        <tr><td><font point-size="12" color="#666666">[C4 Model: Level 1 - System Context]</font></td></tr>
    </table>>;

    subgraph cluster_users {
        label=""; style=invis; rank=same;
        purchasing [label=<<table border="0" cellborder="0" cellspacing="0"><tr><td><b>Head of Purchasing</b></td></tr><tr><td><font point-size="9" color="#E0E0E0">[Person: Internal]</font></td></tr><hr/><tr><td><font point-size="9">Manages inventory, creates POs,<br/>reviews AI purchasing suggestions</font></td></tr></table>>, fillcolor="#08427B", fontcolor="#FFFFFF"];
        warehouse [label=<<table border="0" cellborder="0" cellspacing="0"><tr><td><b>Warehousing Officer</b></td></tr><tr><td><font point-size="9" color="#E0E0E0">[Person: Internal]</font></td></tr><hr/><tr><td><font point-size="9">Receives dock shipments, acknowledges<br/>GRNs, and tracks stock movements</font></td></tr></table>>, fillcolor="#08427B", fontcolor="#FFFFFF"];
        sales [label=<<table border="0" cellborder="0" cellspacing="0"><tr><td><b>Head of Sales</b></td></tr><tr><td><font point-size="9" color="#E0E0E0">[Person: Internal]</font></td></tr><hr/><tr><td><font point-size="9">Checks stock availability, generates<br/>Sales Invoices, coordinates orders</font></td></tr></table>>, fillcolor="#08427B", fontcolor="#FFFFFF"];
        accounting [label=<<table border="0" cellborder="0" cellspacing="0"><tr><td><b>Head of Accounting</b></td></tr><tr><td><font point-size="9" color="#E0E0E0">[Person: Internal]</font></td></tr><hr/><tr><td><font point-size="9">Reviews valuation reports, audits<br/>movements, ensures PAS 2 compliance</font></td></tr></table>>, fillcolor="#08427B", fontcolor="#FFFFFF"];
        admin [label=<<table border="0" cellborder="0" cellspacing="0"><tr><td><b>System Administrator</b></td></tr><tr><td><font point-size="9" color="#E0E0E0">[Person: Internal]</font></td></tr><hr/><tr><td><font point-size="9">Manages user accounts, assigns roles,<br/>and configures system RBAC</font></td></tr></table>>, fillcolor="#08427B", fontcolor="#FFFFFF"];
    }

    ims [label=<<table border="0" cellborder="0" cellspacing="0"><tr><td><font point-size="14"><b>RVTI Inventory Management System</b></font></td></tr><tr><td><font point-size="10" color="#E0E0E0">[Software System: Frappe v15 / Custom App]</font></td></tr><hr/><tr><td><font point-size="10">Provides centralized inventory tracking, role-based dashboards,<br/>automated GRN and Sales Invoicing, duplicate PO detection,<br/>PAS 2 inventory valuation, and Human-in-the-Loop AI recommendations.</font></td></tr></table>>, fillcolor="#1168BD", fontcolor="#FFFFFF", margin="0.4,0.25"];

    subgraph cluster_external {
        label=""; style=invis; rank=same;
        supplier [label=<<table border="0" cellborder="0" cellspacing="0"><tr><td><b>Supplier</b></td></tr><tr><td><font point-size="9" color="#444444">[External System / Vendor]</font></td></tr><hr/><tr><td><font point-size="9">Fulfills purchase orders and delivers<br/>commercial stock with shipping documents</font></td></tr></table>>, fillcolor="#999999", fontcolor="#FFFFFF"];
        customer [label=<<table border="0" cellborder="0" cellspacing="0"><tr><td><b>Customer</b></td></tr><tr><td><font point-size="9" color="#444444">[External System / Client]</font></td></tr><hr/><tr><td><font point-size="9">Receives sales invoices and goods<br/>fulfillment from RVTI sales orders</font></td></tr></table>>, fillcolor="#999999", fontcolor="#FFFFFF"];
    }

    purchasing -> ims [label="Creates POs, reviews AI alerts, updates prices\\n[HTTPS / Browser]"];
    warehouse -> ims [label="Acknowledges GRNs, tracks stock movement\\n[HTTPS / Browser]"];
    sales -> ims [label="Views stock availability, generates Sales Invoices\\n[HTTPS / Browser]"];
    accounting -> ims [label="Accesses PAS 2 valuation & compliance reports\\n[HTTPS / Browser]"];
    admin -> ims [label="Manages accounts & assigns role permissions\\n[HTTPS / Browser]"];

    ims -> supplier [label="Sends Purchase Orders\\n[Email / PDF]"];
    ims -> customer [label="Issues Sales Invoices\\n[Email / PDF]"];
}
```

---

## Level 2 — Container Diagram

The Container diagram reveals the high-level deployable units inside the system boundary, their runtime environments, and inter-service communication protocols.

![Level 2 – Container Diagram](c4v5_level2.png)

### Containers Breakdown
1. **Web Application Container (`Frappe Framework v15 / inventory_app`):** Hosts Jinja2 templates, dynamic role dashboard (`role_manager.html`), custom client modules (`public/rvti/`), REST/RPC API controllers (`auth.py`), and MariaDB ORM models. Listens externally on **Port 8000**.
2. **AI Service Container (`Python FastAPI Microservice`):** Standalone service providing predictive stock analysis, duplicate PO matching, and slow-moving item classification. Operates on port 8001 internally.
3. **Redis Cache & Task Queue (`Redis 7`):** Fast in-memory cache for user authentication sessions, CSRF token verifications, and background task queuing (Port 6379).
4. **Background Worker (`Frappe Worker Process`):** Asynchronous Python worker consuming scheduled jobs (periodic PAS 2 reports, email alerts) without blocking user HTTP requests.
5. **Database (`MariaDB 10.6`):** Durable relational persistence storing all DocTypes with `utf8mb4` character set encoding.

---

## Level 3 — Component Diagram

The Component diagram inspects the Web Application container, detailing its internal software modules, UI routing layers, and how each user role maps to specific operational components.

![Level 3 – Component Diagram](c4v5_level3.png)

### Web Application Components
* **Dynamic Role Dashboard & Sidebar Shell (`role_manager.html`, `app.js`, `ui.js`):** Client-side presentation layer featuring dynamic role switching, collapsible navigation drawer, KPI summary metrics, and tab switcher.
* **User & Access Control Module (`auth.py`):** Handles `register_user`, session hooks (`on_login`/`on_logout`), user list retrieval (`get_rvti_users`), role modifications, and CSRF security verification.
* **Inventory & Warehouse Module (`RVTIItem`, `RVTIWarehouse`, `views-inventory.js`):** Item master registry, standard rates, stock thresholds, and multi-warehouse balance tracking.
* **Procurement & PO Module (`RVTISupplier`, `views-orders.js`):** PO authoring, supplier linkage, pre-submission duplicate PO checks.
* **Receiving & GRN Module (`RVTIStockEntry` - Material Receipt):** Physical receiving workflow, discrepancy verification against PO, and GRN acknowledgment updating the stock ledger.
* **Sales Invoicing Module (`RVTICustomer`, `views-sales-reports.js`):** Sales invoice creation, customer fulfillment, and real-time stock deduction.
* **Stock Analysis & Reporting Module (`Frappe Reports`, PAS 2 Engine):** Computes inventory valuation using Lower of Cost and Net Realizable Value, aging reports, and slow-moving stock identification.
* **AI Assistant Connector (HITL) (`Python REST Client`):** Dispatches stock and PO payloads to the AI container, formatting recommendations for human-in-the-loop review and approval.

---

## Level 4 — Code Diagram (Class & Document Object Model)

Level 4 fulfills the authentic 4th "C" of Simon Brown's C4 model by providing the **UML Class Diagram and Document Object Model** implemented in Python and Frappe Framework.

![Level 4 – Code Diagram](c4v5_level4.png)

### 🧒 Plain-English Explanation (Simple Enough for Anyone to Understand)

Think of our system's code like running a real-world store:

1. **🏛️ The Building Block (`frappe.model.document.Document`):**
   * The master rulebook. Every record in our system follows this rulebook so that it gets a unique ID number, timestamps, and automatic security checks (`validate()` to catch mistakes, and `on_submit()` to lock receipts so no one can secretly alter them).
2. **📦 The Master Cards (What We Keep Track Of):**
   * **Product Card (`RVTIItem`):** Like a price tag and spec sheet. Remembers what the item is, what it costs, when stock is running low (`check_reorder_level()`), and its legal accounting value (`calculate_pas2_valuation()`).
   * **Supplier Profile (`RVTISupplier`):** Who we buy our stock from.
   * **Customer Profile (`RVTICustomer`):** Who buys our stock from us.
   * **Warehouse Room (`RVTIWarehouse`):** Where the goods are physically kept on shelves.
3. **📋 The Activity Records (Every Time Goods Move In or Out):**
   * **Stock Movement Slip (`RVTIStockEntry`):** The official receipt created whenever shipments arrive at the dock (GRN), items are sold, or goods move between shelves.
   * **Slip Row Items (`RVTIStockEntryItem`):** The itemized lines on the slip saying: *"50 bearings at ₱120 each = ₱6,000 going to Main Warehouse"*.
4. **🛡️ The System Helpers (Security & Smart Intelligence):**
   * **Security Gatekeeper (`auth.py`):** Checks your password, greets you when you log in, and decides which buttons and screens you are allowed to see based on your job role.
   * **AI Smart Assistant (`AIAssistantConnector`):** A friendly robot co-pilot that watches orders in real time. It catches duplicate purchase orders before money is wasted and recommends when it's time to restock!

---

### Graphviz DOT Specification (Level 4 Code)
```dot
digraph C4_Code_Friendly {
    graph [rankdir=TB, splines=ortho, bgcolor="#FFFFFF", fontname="Arial", fontsize=14, compound=true, nodesep=0.6, ranksep=0.7];
    node [shape=box, style="filled,rounded", fontname="Arial", fontsize=10, margin="0.15,0.12"];
    edge [fontname="Arial", fontsize=9, color="#4A5568", fontcolor="#2D3748", arrowsize=0.85, penwidth=1.2];

    labelloc="t";
    label=<<table border="0" cellborder="0" cellspacing="4">
        <tr><td><font point-size="19" color="#1A365D"><b>Level 4: Code Architecture — How the System Works Inside</b></font></td></tr>
        <tr><td><font point-size="12" color="#4A5568">Simple view of our Python Classes &amp; Data Records: What they remember and what they do</font></td></tr>
    </table>>;

    // 1. Framework Base
    subgraph cluster_foundation {
        label=<<font point-size="12" color="#2B6CB0"><b>1. The Building Block (Framework Base)</b></font>>;
        style="rounded,dashed"; color="#90CDF4"; bgcolor="#EBF8FF"; margin="16";
        base_doc [label=<<table border="0" cellborder="0" cellspacing="2" width="340">
            <tr><td bgcolor="#2B6CB0" align="center"><font color="#FFFFFF" point-size="11"><b>Frappe Document (Base Class)</b></font><br/><font color="#EBF8FF" point-size="8">The standard blueprint every record inherits from</font></td></tr>
            <hr/><tr><td align="left"><b>What it remembers for everyone:</b></td></tr>
            <tr><td align="left"><font color="#4A5568">&bull; <b>name:</b> Unique ID number / code</font></td></tr>
            <tr><td align="left"><font color="#4A5568">&bull; <b>docstatus:</b> 0 = Draft, 1 = Submitted, 2 = Cancelled</font></td></tr>
            <tr><td align="left"><font color="#4A5568">&bull; <b>owner &amp; timestamps:</b> Who created it and when</font></td></tr>
            <hr/><tr><td align="left"><b>Automatic safety rules:</b></td></tr>
            <tr><td align="left"><font color="#2B6CB0">&bull; <b>validate():</b> Checks for mistakes before saving</font></td></tr>
            <tr><td align="left"><font color="#2B6CB0">&bull; <b>on_submit():</b> Locks the record so it cannot be tampered with</font></td></tr>
        </table>>, fillcolor="#FFFFFF", color="#2B6CB0", penwidth=1.5];
    }

    // 2. Master Cards
    subgraph cluster_master_data {
        label=<<font point-size="12" color="#2C7A7B"><b>2. The Master Cards (The Things We Track in the Business)</b></font>>;
        style="rounded"; color="#81E6D9"; bgcolor="#E6FFFA"; margin="16";
        item [label=<<table border="0" cellborder="0" cellspacing="2" width="280">
            <tr><td bgcolor="#319795" align="center"><font color="#FFFFFF" point-size="11"><b>Product Card (RVTIItem)</b></font><br/><font color="#E6FFFA" point-size="8">Information about each product in the warehouse</font></td></tr>
            <hr/><tr><td align="left"><b>Remembers:</b> Item Code, Name, Selling Price, Cost, Reorder Level, PAS 2 Value</td></tr>
            <hr/><tr><td align="left"><b>Smart Actions:</b> check_reorder_level(), calculate_pas2_valuation()</td></tr>
        </table>>, fillcolor="#FFFFFF", color="#319795", penwidth=1.5];
        supplier [label=<<table border="0" cellborder="0" cellspacing="2" width="230">
            <tr><td bgcolor="#319795" align="center"><font color="#FFFFFF" point-size="11"><b>Supplier Profile (RVTISupplier)</b></font><br/><font color="#E6FFFA" point-size="8">The vendor who sells goods to RVTI</font></td></tr>
            <hr/><tr><td align="left"><b>Remembers:</b> Company Name, Email, Contact No, Terms</td></tr>
        </table>>, fillcolor="#FFFFFF", color="#319795", penwidth=1.5];
        customer [label=<<table border="0" cellborder="0" cellspacing="2" width="230">
            <tr><td bgcolor="#319795" align="center"><font color="#FFFFFF" point-size="11"><b>Customer Profile (RVTICustomer)</b></font><br/><font color="#E6FFFA" point-size="8">The client who buys goods from RVTI</font></td></tr>
            <hr/><tr><td align="left"><b>Remembers:</b> Client Name, Email, Order History</td></tr>
        </table>>, fillcolor="#FFFFFF", color="#319795", penwidth=1.5];
        warehouse [label=<<table border="0" cellborder="0" cellspacing="2" width="230">
            <tr><td bgcolor="#319795" align="center"><font color="#FFFFFF" point-size="11"><b>Warehouse Room (RVTIWarehouse)</b></font><br/><font color="#E6FFFA" point-size="8">Physical location where goods are kept</font></td></tr>
            <hr/><tr><td align="left"><b>Remembers:</b> Room Name, Location / Rack</td></tr>
            <hr/><tr><td align="left"><b>Smart Action:</b> get_bin_balance() (counts items in room)</td></tr>
        </table>>, fillcolor="#FFFFFF", color="#319795", penwidth=1.5];
    }

    // 3. Activity Records
    subgraph cluster_transactions {
        label=<<font point-size="12" color="#C05621"><b>3. The Activity Records (Every Time Goods Move In or Out)</b></font>>;
        style="rounded"; color="#FBD38D"; bgcolor="#FFFAF0"; margin="16";
        stock_entry [label=<<table border="0" cellborder="0" cellspacing="2" width="310">
            <tr><td bgcolor="#DD6B20" align="center"><font color="#FFFFFF" point-size="11"><b>Stock Movement Slip (RVTIStockEntry)</b></font><br/><font color="#FFFAF0" point-size="8">The official receipt when items arrive, move, or leave</font></td></tr>
            <hr/><tr><td align="left"><b>Remembers:</b> Type ("GRN Receipt", "Sold", "Moved"), Date, Totals, GRN Acknowledged</td></tr>
            <hr/><tr><td align="left"><b>Key Actions:</b> acknowledge_grn(), detect_duplicate_po(), post_to_stock_ledger()</td></tr>
        </table>>, fillcolor="#FFFFFF", color="#DD6B20", penwidth=1.5];
        stock_entry_item [label=<<table border="0" cellborder="0" cellspacing="2" width="280">
            <tr><td bgcolor="#DD6B20" align="center"><font color="#FFFFFF" point-size="11"><b>Slip Row Item (RVTIStockEntryItem)</b></font><br/><font color="#FFFAF0" point-size="8">Each single line item written on the slip</font></td></tr>
            <hr/><tr><td align="left"><b>Remembers:</b> Product, Quantity, Unit Price, Source / Target Warehouse</td></tr>
            <hr/><tr><td align="left"><b>Key Action:</b> calculate_amount() (qty * price)</td></tr>
        </table>>, fillcolor="#FFFFFF", color="#DD6B20", penwidth=1.5];
    }

    // 4. System Helpers
    subgraph cluster_helpers {
        label=<<font point-size="12" color="#6B46C1"><b>4. The System Helpers (Security &amp; AI Intelligence)</b></font>>;
        style="rounded"; color="#D6BCFA"; bgcolor="#FAF5FF"; margin="16";
        auth_manager [label=<<table border="0" cellborder="0" cellspacing="2" width="280">
            <tr><td bgcolor="#805AD5" align="center"><font color="#FFFFFF" point-size="11"><b>Security Gate (auth.py)</b></font><br/><font color="#FAF5FF" point-size="8">Checks logins and protects user permissions</font></td></tr>
            <hr/><tr><td align="left"><b>Actions:</b> on_login(), register_user(), update_user_role(), verify_csrf()</td></tr>
        </table>>, fillcolor="#FFFFFF", color="#805AD5", penwidth=1.5];
        ai_connector [label=<<table border="0" cellborder="0" cellspacing="2" width="280">
            <tr><td bgcolor="#805AD5" align="center"><font color="#FFFFFF" point-size="11"><b>AI Smart Assistant (AIAssistantConnector)</b></font><br/><font color="#FAF5FF" point-size="8">Friendly robot helper that prevents mistakes</font></td></tr>
            <hr/><tr><td align="left"><b>Actions:</b> detect_duplicate_po(), get_reorder_recommendations(), evaluate_slow_moving()</td></tr>
        </table>>, fillcolor="#FFFFFF", color="#805AD5", penwidth=1.5];
    }

    // Relationships
    item -> base_doc [label="inherits basic document rules", style="dashed", color="#2B6CB0"];
    stock_entry -> base_doc [label="inherits basic document rules", style="dashed", color="#2B6CB0"];
    supplier -> base_doc [style="dashed", color="#2B6CB0"];
    customer -> base_doc [style="dashed", color="#2B6CB0"];
    warehouse -> base_doc [style="dashed", color="#2B6CB0"];

    stock_entry -> stock_entry_item [label="A slip has 1 or more item rows", penwidth=2.0, color="#DD6B20"];
    stock_entry_item -> item [label="Says which product was moved", color="#319795"];
    stock_entry_item -> warehouse [label="Says which room it is in", color="#319795"];
    stock_entry -> supplier [label="Linked if buying from vendor", color="#718096"];
    stock_entry -> customer [label="Linked if selling to client", color="#718096"];

    stock_entry -> ai_connector [label="Asks AI: 'Is this order a duplicate?'", color="#805AD5", style="bold"];
    item -> ai_connector [label="Sends sales velocity to classify slow stock", color="#805AD5"];
    auth_manager -> base_doc [label="Sets permissions on User accounts", color="#805AD5"];
}
```

---

## Actor–Module & Swimlane Traceability Matrix

| Swimlane ID & Process | Primary Actor | C4 Level 3 Component | C4 Level 4 Code Entities |
|:---|:---|:---|:---|
| **01. Manage Users** | System Administrator | User & Access Control Module | `RVTIAuthManager`, `User`, `Role` |
| **02. Acknowledge GRN** | Warehousing Officer | Receiving & GRN Module | `RVTIStockEntry`, `RVTIStockEntryItem`, `RVTIWarehouse` |
| **03. Manage Inventory** | Head of Purchasing / Warehousing | Inventory & Warehouse Module | `RVTIItem`, `RVTIWarehouse` |
| **04. Create Purchase Order** | Head of Purchasing | Procurement & PO Module + AI Connector | `RVTIStockEntry`, `RVTISupplier`, `AIAssistantConnector` |
| **05. Generate Sales Invoice** | Head of Sales | Sales Invoicing Module | `RVTIStockEntry`, `RVTICustomer`, `RVTIItem` |
| **06. Manage Reports** | Head of Accounting | Stock Analysis & Reporting Module | `RVTIItem` (`calculate_pas2_valuation`), Stock Ledger |

---

## Summary of File Artifacts in this Folder

| File | Type | Description |
|:---|:---|:---|
| [`c4v5_level1.dot`](c4v5_level1.dot) | Graphviz DOT | Level 1: System Context Diagram Source |
| [`c4v5_level1.png`](c4v5_level1.png) | Image (PNG) | Level 1: System Context Diagram Render |
| [`c4v5_level1.svg`](c4v5_level1.svg) | Vector (SVG / Draw.io) | Level 1: Editable Vector Diagram |
| [`c4v5_level2.dot`](c4v5_level2.dot) | Graphviz DOT | Level 2: Container Diagram Source |
| [`c4v5_level2.png`](c4v5_level2.png) | Image (PNG) | Level 2: Container Diagram Render |
| [`c4v5_level2.svg`](c4v5_level2.svg) | Vector (SVG / Draw.io) | Level 2: Editable Vector Diagram |
| [`c4v5_level3.dot`](c4v5_level3.dot) | Graphviz DOT | Level 3: Component Diagram Source |
| [`c4v5_level3.png`](c4v5_level3.png) | Image (PNG) | Level 3: Component Diagram Render |
| [`c4v5_level3.svg`](c4v5_level3.svg) | Vector (SVG / Draw.io) | Level 3: Editable Vector Diagram |
| [`c4v5_level4.dot`](c4v5_level4.dot) | Graphviz DOT | Level 4: Code Diagram Source |
| [`c4v5_level4.png`](c4v5_level4.png) | Image (PNG) | Level 4: Code Diagram Render |
| [`c4v5_level4.svg`](c4v5_level4.svg) | Vector (SVG / Draw.io) | Level 4: Editable Vector Diagram |


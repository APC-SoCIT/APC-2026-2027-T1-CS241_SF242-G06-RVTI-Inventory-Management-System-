import os
import subprocess

DOT_PATH = r"C:\Program Files\Graphviz\bin\dot.exe"
OUTPUT_DIR = r"c:\Users\Ced\Documents\GitHub\APC-2026-2027-T1-CS241_SF242-G06-RVTI-Inventory-Management-System-\docs\MSYADD1\C4\CURRENT_c4v5_diagrams"

os.makedirs(OUTPUT_DIR, exist_ok=True)

# -------------------------------------------------------------
# LEVEL 1: SYSTEM CONTEXT
# -------------------------------------------------------------
level1_dot = """digraph C4_Context {
    graph [rankdir=TB, splines=spline, bgcolor="#FFFFFF", fontname="Arial", fontsize=14, compound=true];
    node [shape=box, style="filled,rounded", fontname="Arial", fontsize=11, margin="0.25,0.18"];
    edge [fontname="Arial", fontsize=9, color="#666666", fontcolor="#333333", arrowsize=0.8];

    labelloc="t";
    label=<<table border="0" cellborder="0">
        <tr><td><font point-size="18"><b>System Context Diagram - RVTI Inventory Management System (v5)</b></font></td></tr>
        <tr><td><font point-size="12" color="#666666">[C4 Model: Level 1 - System Context]</font></td></tr>
    </table>>;

    // Human Actors (Internal)
    subgraph cluster_users {
        label="";
        style=invis;
        rank=same;

        purchasing [label=<<table border="0" cellborder="0" cellspacing="0">
            <tr><td><b>Head of Purchasing</b></td></tr>
            <tr><td><font point-size="9" color="#E0E0E0">[Person: Internal]</font></td></tr>
            <hr/>
            <tr><td><font point-size="9">Manages inventory, creates POs,<br/>reviews AI purchasing suggestions</font></td></tr>
        </table>>, fillcolor="#08427B", fontcolor="#FFFFFF"];

        warehouse [label=<<table border="0" cellborder="0" cellspacing="0">
            <tr><td><b>Warehousing Officer</b></td></tr>
            <tr><td><font point-size="9" color="#E0E0E0">[Person: Internal]</font></td></tr>
            <hr/>
            <tr><td><font point-size="9">Receives dock shipments, acknowledges<br/>GRNs, and tracks stock movements</font></td></tr>
        </table>>, fillcolor="#08427B", fontcolor="#FFFFFF"];

        sales [label=<<table border="0" cellborder="0" cellspacing="0">
            <tr><td><b>Head of Sales</b></td></tr>
            <tr><td><font point-size="9" color="#E0E0E0">[Person: Internal]</font></td></tr>
            <hr/>
            <tr><td><font point-size="9">Checks stock availability, generates<br/>Sales Invoices, coordinates orders</font></td></tr>
        </table>>, fillcolor="#08427B", fontcolor="#FFFFFF"];

        accounting [label=<<table border="0" cellborder="0" cellspacing="0">
            <tr><td><b>Head of Accounting</b></td></tr>
            <tr><td><font point-size="9" color="#E0E0E0">[Person: Internal]</font></td></tr>
            <hr/>
            <tr><td><font point-size="9">Reviews valuation reports, audits<br/>movements, ensures PAS 2 compliance</font></td></tr>
        </table>>, fillcolor="#08427B", fontcolor="#FFFFFF"];

        admin [label=<<table border="0" cellborder="0" cellspacing="0">
            <tr><td><b>System Administrator</b></td></tr>
            <tr><td><font point-size="9" color="#E0E0E0">[Person: Internal]</font></td></tr>
            <hr/>
            <tr><td><font point-size="9">Manages user accounts, assigns roles,<br/>and configures system RBAC</font></td></tr>
        </table>>, fillcolor="#08427B", fontcolor="#FFFFFF"];
    }

    // Central System
    ims [label=<<table border="0" cellborder="0" cellspacing="0">
        <tr><td><font point-size="14"><b>RVTI Inventory Management System</b></font></td></tr>
        <tr><td><font point-size="10" color="#E0E0E0">[Software System: Frappe v15 / Custom App]</font></td></tr>
        <hr/>
        <tr><td><font point-size="10">Provides centralized inventory tracking, role-based dashboards,<br/>automated GRN and Sales Invoicing, duplicate PO detection,<br/>PAS 2 inventory valuation, and Human-in-the-Loop AI recommendations.</font></td></tr>
    </table>>, fillcolor="#1168BD", fontcolor="#FFFFFF", margin="0.4,0.25"];

    // External Parties
    subgraph cluster_external {
        label="";
        style=invis;
        rank=same;

        supplier [label=<<table border="0" cellborder="0" cellspacing="0">
            <tr><td><b>Supplier</b></td></tr>
            <tr><td><font point-size="9" color="#444444">[External System / Vendor]</font></td></tr>
            <hr/>
            <tr><td><font point-size="9">Fulfills purchase orders and delivers<br/>commercial stock with shipping documents</font></td></tr>
        </table>>, fillcolor="#999999", fontcolor="#FFFFFF"];

        customer [label=<<table border="0" cellborder="0" cellspacing="0">
            <tr><td><b>Customer</b></td></tr>
            <tr><td><font point-size="9" color="#444444">[External System / Client]</font></td></tr>
            <hr/>
            <tr><td><font point-size="9">Receives sales invoices and goods<br/>fulfillment from RVTI sales orders</font></td></tr>
        </table>>, fillcolor="#999999", fontcolor="#FFFFFF"];
    }

    // Relationships
    purchasing -> ims [label="Creates POs, reviews AI alerts, updates prices\\n[HTTPS / Browser]"];
    warehouse -> ims [label="Acknowledges GRNs, tracks stock movement\\n[HTTPS / Browser]"];
    sales -> ims [label="Views stock availability, generates Sales Invoices\\n[HTTPS / Browser]"];
    accounting -> ims [label="Accesses PAS 2 valuation & compliance reports\\n[HTTPS / Browser]"];
    admin -> ims [label="Manages accounts & assigns role permissions\\n[HTTPS / Browser]"];

    ims -> supplier [label="Sends Purchase Orders\\n[Email / PDF]"];
    ims -> customer [label="Issues Sales Invoices\\n[Email / PDF]"];

    // Legend
    subgraph cluster_legend {
        rank=sink;
        label="Legend";
        fontsize=10;
        style="dashed,rounded";
        color="#CCCCCC";
        legend_person [label="Internal Person", fillcolor="#08427B", fontcolor="#FFFFFF", shape=box, style="filled,rounded", fontsize=9];
        legend_sys [label="Internal System", fillcolor="#1168BD", fontcolor="#FFFFFF", shape=box, style="filled,rounded", fontsize=9];
        legend_ext [label="External System", fillcolor="#999999", fontcolor="#FFFFFF", shape=box, style="filled,rounded", fontsize=9];
    }
}
"""

# -------------------------------------------------------------
# LEVEL 2: CONTAINER DIAGRAM
# -------------------------------------------------------------
level2_dot = """digraph C4_Container {
    graph [rankdir=TB, splines=spline, bgcolor="#FFFFFF", fontname="Arial", fontsize=14, compound=true];
    node [shape=box, style="filled,rounded", fontname="Arial", fontsize=11, margin="0.25,0.18"];
    edge [fontname="Arial", fontsize=9, color="#555555", fontcolor="#333333", arrowsize=0.8];

    labelloc="t";
    label=<<table border="0" cellborder="0">
        <tr><td><font point-size="18"><b>Container Diagram - RVTI Inventory Management System (v5)</b></font></td></tr>
        <tr><td><font point-size="12" color="#666666">[C4 Model: Level 2 - Containers]</font></td></tr>
    </table>>;

    // Users
    subgraph cluster_actors {
        label="";
        style=invis;
        rank=same;

        users [label=<<table border="0" cellborder="0" cellspacing="0">
            <tr><td><b>RVTI Internal Users</b></td></tr>
            <tr><td><font point-size="9" color="#E0E0E0">[Persons: Purchasing, Warehouse, Sales, Accounting, Admin]</font></td></tr>
            <hr/>
            <tr><td><font point-size="9">Access role-specific workspaces, dynamic dashboard,<br/>and inventory workflows via desktop web browsers</font></td></tr>
        </table>>, fillcolor="#08427B", fontcolor="#FFFFFF"];
    }

    // System Boundary
    subgraph cluster_system {
        label="RVTI Inventory Management System Boundary [Docker Environment / Linux Host]";
        fontname="Arial";
        fontsize=12;
        fontcolor="#2A4B7C";
        style="dashed,rounded";
        color="#1168BD";
        bgcolor="#F4F8FC";

        web [label=<<table border="0" cellborder="0" cellspacing="0">
            <tr><td><font point-size="13"><b>Web Application</b></font></td></tr>
            <tr><td><font point-size="9" color="#E0E0E0">[Container: Frappe Framework v15 / Python / JS / Jinja2]</font></td></tr>
            <hr/>
            <tr><td><font point-size="9">Serves dynamic role dashboard, sidebar navigation,<br/>custom DocTypes (Item, Stock Entry, PO), auth endpoints,<br/>and core business logic. Listens on Port 8000.</font></td></tr>
        </table>>, fillcolor="#1168BD", fontcolor="#FFFFFF", margin="0.3,0.2"];

        ai [label=<<table border="0" cellborder="0" cellspacing="0">
            <tr><td><font point-size="13"><b>AI Service</b></font></td></tr>
            <tr><td><font point-size="9" color="#E0E0E0">[Container: Python FastAPI Microservice]</font></td></tr>
            <hr/>
            <tr><td><font point-size="9">Analyzes stock trends, detects duplicate POs,<br/>identifies slow-moving items, and generates<br/>HITL purchasing suggestions.</font></td></tr>
        </table>>, fillcolor="#1168BD", fontcolor="#FFFFFF", margin="0.3,0.2"];

        redis [label=<<table border="0" cellborder="0" cellspacing="0">
            <tr><td><font point-size="13"><b>Redis Cache &amp; Queue</b></font></td></tr>
            <tr><td><font point-size="9" color="#E0E0E0">[Container: Redis 7 In-Memory Store]</font></td></tr>
            <hr/>
            <tr><td><font point-size="9">Caches authenticated user sessions, CSRF tokens,<br/>and manages background job message queues.</font></td></tr>
        </table>>, fillcolor="#2B78E4", fontcolor="#FFFFFF", shape=cylinder, margin="0.25,0.2"];

        worker [label=<<table border="0" cellborder="0" cellspacing="0">
            <tr><td><font point-size="13"><b>Background Worker</b></font></td></tr>
            <tr><td><font point-size="9" color="#E0E0E0">[Container: Frappe Worker Python Process]</font></td></tr>
            <hr/>
            <tr><td><font point-size="9">Consumes asynchronous tasks from Redis:<br/>scheduled PAS 2 reports, email dispatches,<br/>and periodic stock audit calculations.</font></td></tr>
        </table>>, fillcolor="#1168BD", fontcolor="#FFFFFF", margin="0.3,0.2"];

        db [label=<<table border="0" cellborder="0" cellspacing="0">
            <tr><td><font point-size="13"><b>Database</b></font></td></tr>
            <tr><td><font point-size="9" color="#E0E0E0">[Container: MariaDB 10.6 Relational DB]</font></td></tr>
            <hr/>
            <tr><td><font point-size="9">Persists users, roles, RVTIItems, Stock Entries,<br/>Suppliers, Customers, audit logs, and reports.<br/>Configured with utf8mb4 encoding.</font></td></tr>
        </table>>, fillcolor="#2B78E4", fontcolor="#FFFFFF", shape=cylinder, margin="0.3,0.25"];
    }

    // External Parties
    supplier [label=<<table border="0" cellborder="0" cellspacing="0">
        <tr><td><b>Supplier</b></td></tr>
        <tr><td><font point-size="9" color="#444444">[External Vendor]</font></td></tr>
        <hr/>
        <tr><td><font point-size="9">Receives purchase orders</font></td></tr>
    </table>>, fillcolor="#999999", fontcolor="#FFFFFF"];

    customer [label=<<table border="0" cellborder="0" cellspacing="0">
        <tr><td><b>Customer</b></td></tr>
        <tr><td><font point-size="9" color="#444444">[External Client]</font></td></tr>
        <hr/>
        <tr><td><font point-size="9">Receives sales invoices</font></td></tr>
    </table>>, fillcolor="#999999", fontcolor="#FFFFFF"];

    // Relationships
    users -> web [label="Interacts with role dashboard\\n[HTTPS on Port 8000]"];
    web -> db [label="Reads & writes persistent DocTypes\\n[SQL / Internal Docker Network: 3306]"];
    web -> ai [label="Requests duplicate check & suggestions\\n[REST / HTTP: 8001]"];
    web -> redis [label="Caches sessions, enqueues jobs\\n[TCP / Redis Protocol: 6379]"];
    redis -> worker [label="Dispatches queued background tasks\\n[TCP: 6379]"];
    worker -> db [label="Persists report outputs & status\\n[SQL: 3306]"];
    ai -> db [label="Queries historical item records\\n[SQL (Read-only): 3306]"];

    web -> supplier [label="Sends approved Purchase Orders\\n[Email / SMTP]"];
    web -> customer [label="Sends Sales Invoices\\n[Email / SMTP]"];
}
"""

# -------------------------------------------------------------
# LEVEL 3: COMPONENT DIAGRAM
# -------------------------------------------------------------
level3_dot = """digraph C4_Component {
    graph [rankdir=TB, splines=spline, bgcolor="#FFFFFF", fontname="Arial", fontsize=14, compound=true];
    node [shape=box, style="filled,rounded", fontname="Arial", fontsize=10, margin="0.2,0.15"];
    edge [fontname="Arial", fontsize=8.5, color="#555555", fontcolor="#333333", arrowsize=0.75];

    labelloc="t";
    label=<<table border="0" cellborder="0">
        <tr><td><font point-size="18"><b>Component Diagram - Inside Web Application Container (v5)</b></font></td></tr>
        <tr><td><font point-size="12" color="#666666">[C4 Model: Level 3 - Components]</font></td></tr>
    </table>>;

    // Actors
    subgraph cluster_actors {
        label="";
        style=invis;
        rank=same;

        admin [label=<<table border="0" cellborder="0" cellspacing="0">
            <tr><td><b>System Admin</b></td></tr>
            <tr><td><font point-size="8" color="#E0E0E0">[Person]</font></td></tr>
        </table>>, fillcolor="#08427B", fontcolor="#FFFFFF"];

        purchasing [label=<<table border="0" cellborder="0" cellspacing="0">
            <tr><td><b>Head of Purchasing</b></td></tr>
            <tr><td><font point-size="8" color="#E0E0E0">[Person]</font></td></tr>
        </table>>, fillcolor="#08427B", fontcolor="#FFFFFF"];

        warehouse [label=<<table border="0" cellborder="0" cellspacing="0">
            <tr><td><b>Warehousing Officer</b></td></tr>
            <tr><td><font point-size="8" color="#E0E0E0">[Person]</font></td></tr>
        </table>>, fillcolor="#08427B", fontcolor="#FFFFFF"];

        sales [label=<<table border="0" cellborder="0" cellspacing="0">
            <tr><td><b>Head of Sales</b></td></tr>
            <tr><td><font point-size="8" color="#E0E0E0">[Person]</font></td></tr>
        </table>>, fillcolor="#08427B", fontcolor="#FFFFFF"];

        accounting [label=<<table border="0" cellborder="0" cellspacing="0">
            <tr><td><b>Head of Accounting</b></td></tr>
            <tr><td><font point-size="8" color="#E0E0E0">[Person]</font></td></tr>
        </table>>, fillcolor="#08427B", fontcolor="#FFFFFF"];
    }

    // Container Boundary
    subgraph cluster_web {
        label="Web Application Container [Frappe Framework v15 / inventory_app]";
        fontname="Arial";
        fontsize=12;
        fontcolor="#2A4B7C";
        style="dashed,rounded";
        color="#1168BD";
        bgcolor="#F6F9FD";

        ui_shell [label=<<table border="0" cellborder="0" cellspacing="0">
            <tr><td><b>Dynamic Role Dashboard &amp; Sidebar Shell</b></td></tr>
            <tr><td><font point-size="8" color="#E0E0E0">[Component: role_manager.html, app.js, ui.js]</font></td></tr>
            <hr/>
            <tr><td><font point-size="8">Collapsible sidebar drawer, view switcher,<br/>role switcher dropdown, and responsive UI shell</font></td></tr>
        </table>>, fillcolor="#438DD5", fontcolor="#FFFFFF"];

        auth_mod [label=<<table border="0" cellborder="0" cellspacing="0">
            <tr><td><b>User &amp; Access Control Module</b></td></tr>
            <tr><td><font point-size="8" color="#E0E0E0">[Component: auth.py / Frappe Auth / CSRF]</font></td></tr>
            <hr/>
            <tr><td><font point-size="8">Handles registration, login/logout hooks,<br/>user retrieval, and role assignments</font></td></tr>
        </table>>, fillcolor="#438DD5", fontcolor="#FFFFFF"];

        inv_mod [label=<<table border="0" cellborder="0" cellspacing="0">
            <tr><td><b>Inventory &amp; Warehouse Module</b></td></tr>
            <tr><td><font point-size="8" color="#E0E0E0">[Component: RVTIItem, RVTIWarehouse, views-inventory.js]</font></td></tr>
            <hr/>
            <tr><td><font point-size="8">Item master, standard rates, stock thresholds,<br/>and warehouse bin availability tracking</font></td></tr>
        </table>>, fillcolor="#438DD5", fontcolor="#FFFFFF"];

        proc_mod [label=<<table border="0" cellborder="0" cellspacing="0">
            <tr><td><b>Procurement &amp; PO Module</b></td></tr>
            <tr><td><font point-size="8" color="#E0E0E0">[Component: RVTISupplier, views-orders.js]</font></td></tr>
            <hr/>
            <tr><td><font point-size="8">PO drafting, supplier assignment, duplicate<br/>PO pre-validation, and submission workflow</font></td></tr>
        </table>>, fillcolor="#438DD5", fontcolor="#FFFFFF"];

        grn_mod [label=<<table border="0" cellborder="0" cellspacing="0">
            <tr><td><b>Receiving &amp; GRN Module</b></td></tr>
            <tr><td><font point-size="8" color="#E0E0E0">[Component: RVTIStockEntry (Receipt), Stock Ledger]</font></td></tr>
            <hr/>
            <tr><td><font point-size="8">Goods receipt verification against PO,<br/>discrepancy checking, and GRN acknowledgment</font></td></tr>
        </table>>, fillcolor="#438DD5", fontcolor="#FFFFFF"];

        sales_mod [label=<<table border="0" cellborder="0" cellspacing="0">
            <tr><td><b>Sales Invoicing Module</b></td></tr>
            <tr><td><font point-size="8" color="#E0E0E0">[Component: RVTICustomer, views-sales-reports.js]</font></td></tr>
            <hr/>
            <tr><td><font point-size="8">Sales invoice generation, customer order matching,<br/>and real-time stock deduction verification</font></td></tr>
        </table>>, fillcolor="#438DD5", fontcolor="#FFFFFF"];

        rep_mod [label=<<table border="0" cellborder="0" cellspacing="0">
            <tr><td><b>Stock Analysis &amp; Reporting Module</b></td></tr>
            <tr><td><font point-size="8" color="#E0E0E0">[Component: Frappe Reports, PAS 2 Engine]</font></td></tr>
            <hr/>
            <tr><td><font point-size="8">PAS 2 valuation (Lower of Cost and NRV),<br/>slow/non-moving stock alerts, and audit logs</font></td></tr>
        </table>>, fillcolor="#438DD5", fontcolor="#FFFFFF"];

        ai_conn [label=<<table border="0" cellborder="0" cellspacing="0">
            <tr><td><b>AI Assistant Connector (HITL)</b></td></tr>
            <tr><td><font point-size="8" color="#E0E0E0">[Component: Python REST Client / Adapter]</font></td></tr>
            <hr/>
            <tr><td><font point-size="8">Bridge to AI Service; dispatches stock data<br/>and receives recommendations for human review</font></td></tr>
        </table>>, fillcolor="#438DD5", fontcolor="#FFFFFF"];
    }

    // External Containers
    db [label=<<table border="0" cellborder="0" cellspacing="0">
        <tr><td><b>MariaDB Database</b></td></tr>
        <tr><td><font point-size="8" color="#E0E0E0">[Container: Database]</font></td></tr>
    </table>>, fillcolor="#2B78E4", fontcolor="#FFFFFF", shape=cylinder];

    ai_svc [label=<<table border="0" cellborder="0" cellspacing="0">
        <tr><td><b>AI Service Container</b></td></tr>
        <tr><td><font point-size="8" color="#E0E0E0">[Container: FastAPI Microservice]</font></td></tr>
    </table>>, fillcolor="#1168BD", fontcolor="#FFFFFF"];

    // Wiring UI shell to actors
    admin -> ui_shell [label="Logs in / manages roles"];
    purchasing -> ui_shell [label="Navigates Purchasing & Inventory"];
    warehouse -> ui_shell [label="Navigates Dock Receiving & Stock"];
    sales -> ui_shell [label="Navigates Sales Invoicing"];
    accounting -> ui_shell [label="Navigates PAS 2 Reports"];

    // UI Shell to components
    ui_shell -> auth_mod [label="Invokes auth endpoints"];
    ui_shell -> inv_mod [label="Switches to Inventory View"];
    ui_shell -> proc_mod [label="Switches to Orders View"];
    ui_shell -> grn_mod [label="Switches to GRN View"];
    ui_shell -> sales_mod [label="Switches to Sales View"];
    ui_shell -> rep_mod [label="Switches to Reports View"];

    proc_mod -> ai_conn [label="Requests duplicate check"];
    inv_mod -> ai_conn [label="Requests reorder suggestions"];

    // Components to Database & External Service
    auth_mod -> db [label="Validates sessions & roles\\n[SQL]"];
    inv_mod -> db [label="Reads/writes RVTIItem\\n[SQL]"];
    proc_mod -> db [label="Stores PO records\\n[SQL]"];
    grn_mod -> db [label="Commits RVTIStockEntry\\n[SQL]"];
    sales_mod -> db [label="Updates stock & orders\\n[SQL]"];
    rep_mod -> db [label="Queries stock ledger\\n[SQL]"];

    ai_conn -> ai_svc [label="Sends stock/PO payloads\\n[REST / HTTP]"];
}
"""

# -------------------------------------------------------------
# LEVEL 4: CODE DIAGRAM (UML CLASS & DOCUMENT OBJECT MODEL)
# -------------------------------------------------------------
level4_dot = """digraph C4_Code {
    graph [rankdir=BT, splines=spline, bgcolor="#FFFFFF", fontname="Arial", fontsize=14, compound=true];
    node [shape=record, style="filled", fontname="Courier New", fontsize=9.5, fillcolor="#F8FAFC", color="#1168BD"];
    edge [fontname="Arial", fontsize=8.5, color="#444444", arrowsize=0.8];

    labelloc="t";
    label=<<table border="0" cellborder="0">
        <tr><td><font face="Arial" point-size="18"><b>Code Diagram - Core Inventory, Procurement &amp; Auth Architecture (v5)</b></font></td></tr>
        <tr><td><font face="Arial" point-size="12" color="#666666">[C4 Model: Level 4 - Code (Class &amp; Document Object Model)]</font></td></tr>
    </table>>;

    // Base Class
    frappe_doc [label="{«framework»\\nfrappe.model.document.Document|+ name : str\\l+ owner : str\\l+ docstatus : int (0=Draft, 1=Submitted, 2=Cancelled)\\l+ creation : datetime\\l+ modified : datetime\\l|+ insert() : Document\\l+ save() : Document\\l+ submit() : Document\\l+ cancel() : Document\\l+ validate() : void\\l+ before_save() : void\\l+ on_submit() : void\\l+ on_cancel() : void\\l}", fillcolor="#E8F1FC", color="#08427B"];

    // Custom DocTypes
    stock_entry [label="{«doctype»\\nRVTIStockEntry|+ entry_type : str («Material Receipt», «Issue», «Transfer»)\\l+ posting_date : date\\l+ posting_time : time\\l+ supplier : str (Link to RVTISupplier)\\l+ customer : str (Link to RVTICustomer)\\l+ purchase_order : str\\l+ total_qty : float\\l+ total_amount : float\\l+ is_grn_acknowledged : bool\\l+ duplicate_po_flag : bool\\l|+ validate() : void\\l+ on_submit() : void\\l+ on_cancel() : void\\l+ acknowledge_grn(officer: str) : void\\l+ detect_duplicate_po() : bool\\l+ post_to_stock_ledger() : void\\l}", fillcolor="#FFFFFF"];

    stock_entry_item [label="{«doctype»\\nRVTIStockEntryItem|+ parent : str (Link to RVTIStockEntry)\\l+ item_code : str (Link to RVTIItem)\\l+ item_name : str\\l+ qty : float\\l+ transfer_qty : float\\l+ uom : str\\l+ basic_rate : float\\l+ amount : float\\l+ s_warehouse : str (Source Warehouse)\\l+ t_warehouse : str (Target Warehouse)\\l|+ calculate_amount() : float\\l+ validate_warehouse() : void\\l}", fillcolor="#FFFFFF"];

    item [label="{«doctype»\\nRVTIItem|+ item_code : str (Primary Key)\\l+ item_name : str\\l+ item_group : str\\l+ stock_uom : str\\l+ standard_rate : float\\l+ valuation_rate : float\\l+ net_realizable_value : float\\l+ reorder_level : float\\l+ reorder_qty : float\\l+ is_slow_moving : bool\\l|+ check_reorder_level(current_qty: float) : bool\\l+ calculate_pas2_valuation() : float\\l+ get_active_stock(warehouse: str) : float\\l}", fillcolor="#FFFFFF"];

    supplier [label="{«doctype»\\nRVTISupplier|+ supplier_name : str\\l+ supplier_group : str\\l+ email_id : str\\l+ contact_no : str\\l+ payment_terms : str\\l|+ get_pending_pos() : list\\l}", fillcolor="#FFFFFF"];

    customer [label="{«doctype»\\nRVTICustomer|+ customer_name : str\\l+ customer_group : str\\l+ email_id : str\\l+ contact_no : str\\l|+ get_sales_history() : list\\l}", fillcolor="#FFFFFF"];

    warehouse [label="{«doctype»\\nRVTIWarehouse|+ warehouse_name : str\\l+ parent_warehouse : str\\l+ is_group : bool\\l+ location : str\\l|+ get_bin_balance(item_code: str) : float\\l}", fillcolor="#FFFFFF"];

    // Controllers / Services
    auth_controller [label="{«controller»\\nRVTIAuthManager (auth.py)|- session : frappe.Session\\l|+ on_login(login_manager) : void\\l+ on_logout() : void\\l+ register_user(full_name, email, password, role) : dict\\l+ get_rvti_users() : list\\l+ update_user_role(user_email, new_role) : dict\\l+ verify_csrf_token(token: str) : bool\\l}", fillcolor="#FFFBEB", color="#B45309"];

    ai_client [label="{«service_client»\\nAIAssistantConnector|+ base_url : str = «http://ai-service:8001»\\l+ timeout : int = 10\\l|+ detect_duplicate_po(po_payload: dict) : dict\\l+ get_reorder_recommendations(stock_levels: list) : list\\l+ evaluate_slow_moving_stock(history_data: list) : dict\\l}", fillcolor="#F3E8FF", color="#7E22CE"];

    // Inheritance
    stock_entry -> frappe_doc [arrowhead="empty", style="solid", label="inherits"];
    stock_entry_item -> frappe_doc [arrowhead="empty", style="solid", label="inherits"];
    item -> frappe_doc [arrowhead="empty", style="solid", label="inherits"];
    supplier -> frappe_doc [arrowhead="empty", style="solid", label="inherits"];
    customer -> frappe_doc [arrowhead="empty", style="solid", label="inherits"];
    warehouse -> frappe_doc [arrowhead="empty", style="solid", label="inherits"];

    // Relationships (UML)
    stock_entry -> stock_entry_item [arrowhead="diamond", label="1 contains * (Table items)"];
    stock_entry_item -> item [arrowhead="vee", style="dashed", label="references item_code"];
    stock_entry -> supplier [arrowhead="vee", style="dashed", label="references supplier"];
    stock_entry -> customer [arrowhead="vee", style="dashed", label="references customer"];
    stock_entry_item -> warehouse [arrowhead="vee", style="dashed", label="targets warehouse"];

    stock_entry -> ai_client [arrowhead="vee", style="dotted", label="invokes duplicate check"];
    item -> ai_client [arrowhead="vee", style="dotted", label="provides data for AI classification"];
    auth_controller -> frappe_doc [arrowhead="vee", style="dotted", label="creates User & Role docs"];
}
"""

diagrams = {
    "c4v5_level1": level1_dot,
    "c4v5_level2": level2_dot,
    "c4v5_level3": level3_dot,
    "c4v5_level4": level4_dot,
}

for name, dot_src in diagrams.items():
    dot_file = os.path.join(OUTPUT_DIR, f"{name}.dot")
    png_file = os.path.join(OUTPUT_DIR, f"{name}.png")
    
    with open(dot_file, "w", encoding="utf-8") as f:
        f.write(dot_src.strip())
    print(f"Wrote {dot_file}")

    # Render PNG using dot.exe
    cmd = [DOT_PATH, "-Tpng", "-Gdpi=150", dot_file, "-o", png_file]
    res = subprocess.run(cmd, capture_output=True, text=True)
    if res.returncode == 0:
        print(f"Successfully generated {png_file} (Size: {os.path.getsize(png_file)} bytes)")
    else:
        print(f"Error generating {png_file}: {res.stderr}")

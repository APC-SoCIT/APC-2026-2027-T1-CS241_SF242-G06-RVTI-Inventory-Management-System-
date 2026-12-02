# RVTI Inventory Management System

This repository contains the **RVTI Inventory and Supply Management System** built on **Frappe Framework v15**.

---

## 🚀 Quickstart in GitHub Codespaces

When you open this repository in GitHub Codespaces, the development container automatically sets up everything:

1. **Automated Setup (First Run)**:
   - Sets up Debian Bookworm container with Python 3.11, MariaDB 10.11, Redis, and Node.js 20 / Yarn.
   - Configures MariaDB with utf8mb4 encoding for Frappe.
   - Initializes a Frappe v15 bench at \/workspaces/frappe-bench\.
   - Symlinks and installs \inventory_app\ in editable mode directly from this repository (any edits in the repository are instantly reflected in the app).
   - Creates site \mysite.localhost\ and installs \inventory_app\.

2. **Automated Startup (Every Start / Reopen)**:
   - Starts MariaDB & Redis services.
   - Automatically launches Frappe Bench in the background.
   - Automatically forwards and publishes port **8000** (**Frappe Web**).

3. **Accessing Frappe**:
   - Open forwarded port **8000** in your browser or preview pane.
   - **Username**: \Administrator   - **Password**: \dmin   - Custom Auth / Role Manager: \http://localhost:8000/rvti-roles
4. **Troubleshooting / Logs**:
   - Bench background log: \/tmp/frappe-bench.log   - Manual start:
     \\ash
     cd /workspaces/frappe-bench && bench start
     \   - If setting up manually in a non-containerized Codespace:
     \\ash
     bash .devcontainer/setup.sh
     \
---

## 🧪 Running Automated Tests

Run the Auth & RBAC verification test suite:

\\ash
python tests/test_auth_rbac.py
python tests/test_commercial_workflows.py
\
All 8 test cases verify:
1. User registration & default `RVTI Employee` role assignment
2. Duplicate email rejection
3. Required field validations
4. Login audit logging hooks
5. Logout audit logging hooks
6. RBAC DocType permissions matrix (`RVTI Admin` has Full CRUD; `RVTI Employee` has Read-Only)
7. Role switching & role replacement (`set_user_role` replaces previous role)
8. User hard-deletion & successful email re-registration (`delete_user` frees email)

---

## 📦 App Architecture & DocTypes

- **vti_item\**: Inventory item catalog with reorder levels, valuation, unit of measure.
- **vti_warehouse\**: Storage locations and warehouses.
- **vti_stock_entry\**: Stock movement and reconciliation transactions.
- **vti_stock_entry_item\**: Item child table for stock entry lines.
- **vti_supplier\**: Vendor catalog with payment terms (COD, Net 15 to Net 60) and a contact persons table.
- **vti_customer\**: Customer profiles with billing and shipping addresses.
- **rvti_purchase_order**: Draft, Pending Approval, Issued, Completed, plus Rejected.
- **rvti_goods_received_note**: GRN intake (UC-02). Compares received vs ordered quantity and flags shortages, over-delivery and rejected or damaged goods. The Head of Purchasing picks a resolution and writes a note before sign-off.
- **rvti_sales_invoice**: Draft, Issued, Cancelled. Issuing deducts stock.

---

## 👥 Roles & Access Control

- **Administrator**: Full system access, bench settings, and developer tools.
- **RVTI Admin**: Full CRUD permissions across all RVTI DocTypes.
- **RVTI Employee**: Read-only access across RVTI DocTypes.
- **RVTI Purchasing**: POs, GRNs (the Head of Purchasing acknowledges them), inventory records (add, edit, delete), reports.
- **RVTI Warehousing**: Inventory records (add, edit, delete, UC-03) and reports.
- **RVTI Sales**: Invoices and reports.
- **RVTI Accounting**: Invoices (UC-05) and reports. Not read-only.

Login (UC-01): an invalid login is denied and the user retries, with no lockout. Idle sessions expire after 30 minutes, and logout clears the user's server cache and the browser storage. These are applied to System Settings on install and migrate.

The permission table lives in `RBAC_MATRIX` in `inventory_app/auth.py`. The DocType JSON files must match it.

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

Run the Auth & RBAC verification test suite, then the commercial workflow suite (purchase orders, GRNs, sales invoices):

\\ash
python tests/test_auth_rbac.py
python tests/test_commercial_workflows.py
\
All 20 test cases verify:
1. User registration & unassigned default (no business access until role assignment)
2. Duplicate email rejection
3. Required field validations
4. Login audit logging hooks
5. Logout audit logging hooks
6. DocType permission files match the RBAC matrix (new users have no access)
7. Role switching & role replacement (`set_user_role` replaces previous role)
8. User hard-deletion & successful email re-registration (`delete_user` frees email)
9. A non-admin cannot add users
10. Guest self-registration starts unassigned (no role)
11. `RVTI Admin` also gets `System Manager`
12. Admin can create accounts for each of the four job roles, and only RVTI roles
13. A guest cannot pick a job role
14. The agreed permissions (Purchasing, Warehousing, Sales, Accounting)
15. `require_role()` allows the right role and blocks the wrong one
16. Logout clears the user's cache
17. The 15-minute idle timeout is applied without overriding a custom value
18. The roles page lists only the 5 RVTI roles (Frappe's built-in roles are hidden)
19. Only the 5 RVTI roles can be assigned, updated or removed
20. Frappe's unused built-in roles are disabled (hidden), never deleted, and this can be undone

---

## 📦 App Architecture & DocTypes

- **vti_item\**: Inventory item catalog with reorder levels, valuation, unit of measure.
- **vti_warehouse\**: Storage locations and warehouses.
- **vti_stock_entry\**: Stock movement and reconciliation transactions.
- **vti_stock_entry_item\**: Item child table for stock entry lines.
- **vti_supplier\**: Vendor management.
- **vti_customer\**: Customer profiles.
- **rvti_supplier_contact**: Contact persons table on the supplier.
- **rvti_purchase_order** (+ `rvti_purchase_order_item`): Draft → Pending Approval → Issued → Completed, plus Rejected.
- **rvti_grn** (+ `rvti_grn_item`): Goods Received Note with automatic comparison to the PO, mismatch flag and Head of Purchasing sign-off.
- **rvti_sales_invoice** (+ `rvti_sales_invoice_item`): Invoice with stock check, stock deduction and a print format.

Shared logic: `inventory_app/rules.py` (pure rules, no Frappe) and `inventory_app/stock.py` (stock changes and stock logs).

---

## 👥 Roles & Access Control

New sign-ups start **Unassigned** (no access to business data). An admin then assigns one of the **5 RVTI roles** in `/rvti-roles`.

| Role | Who | Can do |
|---|---|---|
| **RVTI Admin** | System admin | Everything, including users and roles |
| **RVTI Purchasing** | Head of Purchasing | Purchase orders, GRNs, inventory, suppliers, reports |
| **RVTI Warehousing** | Warehousing Officer | Inventory records and reports |
| **RVTI Sales** | Head of Sales | Sales invoices, customers, check stock, reports |
| **RVTI Accounting** | Head of Accounting | Sales invoices, customers, read access to purchasing and stock records, reports |

The full table lives in `RBAC_MATRIX` in `inventory_app/inventory_app/auth.py`. After changing it, run:

```bash
python scripts/sync_doctype_permissions.py
bench --site mysite.localhost migrate
```

Session rules (UC-01): idle timeout is 15 minutes, set on install/migrate unless an admin already changed it in System Settings. Logout and timeout both clear the user's cached data and the browser's stored data.


---

## 🧾 Commercial Workflows (UC-02, UC-04, UC-05)

**Purchase order** (`RVTI Purchase Order`): Purchasing creates it as Draft, sends it for approval, and the Head of Purchasing approves (Issued) or rejects it with a reason (Rejected). Who approved and when is recorded. Only Draft orders can be edited. The order becomes Completed automatically when GRNs cover every line, or the Head of Purchasing can close it by hand.

**GRN** (`RVTI GRN`): Created from an Issued PO ("Create GRN" button). Items are prefilled from the PO; enter what actually arrived. The system compares each line with the PO and flags **Shortage**, **Over-delivery** and **Damaged** (rejected quantity or Damaged condition). The Head of Purchasing then acknowledges the GRN, and for a mismatch must choose *Confirmed as Delivered* or *Resolved with Supplier* and write a note. On acknowledgment the GRN is timestamped, stock goes up by the **accepted** quantities only, a Receipt stock log is written, and the PO's received quantities are updated.

**Sales invoice** (`RVTI Sales Invoice`): Sales or Accounting creates a Draft and presses *Issue Invoice*. Stock is checked first and the sale is blocked, with a list of what is short, if any item lacks stock. Otherwise the invoice is recorded, stock is deducted and a Dispatch stock log is written. *Print Invoice* uses the `RVTI Sales Invoice` print format. Accounting can cancel an issued invoice, which puts the stock back.

**Open questions for the team:** RVTI's real invoice numbering convention (the invoice currently uses `RVTI-SI-YYYY-####`), and who approves a PO (currently the Head of Purchasing, set in `PO_APPROVER_ROLES` in `auth.py`).

ERD changes (customer table, GRN and invoice tables): `docs/MSYADD1/ERD/ERD_UPDATE_commercial.md`.

**Hiding Frappe's built-in roles.** On install and migrate, `hide_unused_roles()` (in `auth.py`) disables the Frappe roles this app does not use, so only the five RVTI roles appear in role pickers. Nothing is deleted. To bring them back: `bench --site mysite.localhost execute inventory_app.auth.show_frappe_roles`. The Desk Role list also opens filtered to the RVTI roles by default (`public/js/role_list.js`).

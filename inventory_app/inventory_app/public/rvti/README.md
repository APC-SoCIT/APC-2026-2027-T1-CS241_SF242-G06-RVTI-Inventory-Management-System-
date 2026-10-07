# RVTI Inventory UI

Framework-free UI (HTML, CSS, vanilla JS). No build step, no dependencies.
Open `index.html` in a browser, or serve the folder with any static server.

## Screens (mapped to your use cases)
| Screen | Use case | Who sees it |
|---|---|---|
| Sign in / Register, sign out, 15 min idle timeout | UC-01 Manage User | everyone |
| Inventory (add/edit/delete, stock gauge, AI flags needing confirmation) | UC-03 | Purchasing, Warehousing |
| Goods received (acknowledge GRN, discrepancy check, timestamp) | UC-02 | Purchasing |
| Purchase orders (AI suggestion, edit, approve or reject) | UC-04 | Purchasing |
| Sales invoices (stock check, numbering, save or print) | UC-05 | Sales, Accounting |
| Reports (filters, AI notes, Excel and PDF export, no partial reports) | UC-06 | everyone (report list varies by role) |

Demo logins (password `demo1234`): purchasing@, sales@, accounting@, warehouse@ `rvti.test`.
Demo data lives in browser localStorage. To reset: clear site data for the page.

## Files
- `js/config.js`   app name, currency, invoice prefix, session timeout, backend switch
- `js/data.js`     data layer + role permissions (`R.PERMS`). **This is the file to rewire for Frappe.**
- `js/frappe-adapter.js`  starter Frappe REST adapter (Items only; see comments for DocType mapping)
- `js/views-*.js`  one function per screen
- `js/app.js`      login, shell, router, idle timeout
- `css/styles.css` design tokens at the top (`:root`)

## Using it with Frappe
Copy this folder into your app at `your_app/your_app/public/rvti/`, run `bench build`, then open
`/assets/your_app/rvti/index.html`. Set `backend: 'frappe'` in `js/config.js`. Inside a Frappe site you
can skip the login screen: replace `R.api.auth.current()` with `frappe.session.user` and map `frappe.get_roles()`
to the four roles in `R.PERMS`.
Suggested mapping: Item, Supplier, Purchase Order, Purchase Receipt (GRN), Sales Invoice (Update Stock on).
Each `R.api.*` method in `data.js` is the contract; implement the same method names against `/api/resource/...`.

## Things to know before real use
- The mock login stores passwords in plain text in localStorage. It is for the demo only; use Frappe auth for real.
- "Export to Excel" downloads an `.xls` HTML table that Excel opens; swap in SheetJS if you need true `.xlsx`.
- "PDF" uses the browser print dialog (choose Save as PDF).
- Set `showDemoAccounts: false` in `config.js` to hide the demo buttons.
- Google Fonts load from the internet; the UI falls back to system fonts offline.

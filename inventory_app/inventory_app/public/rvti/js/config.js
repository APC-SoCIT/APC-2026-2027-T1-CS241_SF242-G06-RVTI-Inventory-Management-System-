/* Edit these values to fit your project. */
window.RVTI = window.RVTI || {};
window.RVTI.config = {
  appName: 'RVTI Inventory',
  backend: 'mock',            // 'mock' = browser localStorage demo data, 'frappe' = see js/frappe-adapter.js
  frappeBaseUrl: '',          // '' = same origin as the page
  sessionMinutes: 15,         // inactivity timeout (UC-01)
  currency: '₱',
  invoicePrefix: 'INV',       // invoices become INV-<year>-0001. Change to match your convention.
  reorderTargetMultiplier: 2, // AI suggests ordering up to (reorder level x this) units
  showDemoAccounts: true      // set false before real use
};

/* Edit these values to fit your project. */
window.RVTI = window.RVTI || {};
window.RVTI.config = {
  appName: 'RVTI Inventory',
  backend: 'mock',            // 'mock' = browser localStorage demo data, 'frappe' = see js/frappe-adapter.js
  frappeBaseUrl: '',          // '' = same origin as the page
  sessionMinutes: 15,         // inactivity timeout (UC-01)
  currency: '₱',
  invoicePrefix: '',          // empty => RVTI YY-#### format (e.g. No. 26-0001)
  reorderTargetMultiplier: 2, // AI suggests ordering up to (reorder level x this) units
  showDemoAccounts: true,     // set false before real use
  company: {
    name: 'REISE VERKAUFE TRADERS INCORPORATED',
    drName: 'REISE VERKAUFE TRADERS INC.',
    tagline: 'Manufacturer .Dealer of Construction Chemical & Materials',
    address: 'RM 102 WC BLDG. 192 A. Luna St. Brgy. Poblacion, Mandaluyong',
    drAddressLine1: 'RM 102 WC BLDG. 192 A. LUNA ST.',
    drAddressLine2: 'BRGY. POBLACION MANDALUYONG CITY 1550',
    tel: '8534-5180',
    irTel: '8532-3782',
    irEmail: 'info_rvti2017@yahoo.com',
    irAddressLine1: 'RM 102, WC Bldg. 192 A. Luna St., Brgy. Poblacion',
    irAddressLine2: 'Mandaluyong City',
    drContact: 'Telephone No. 239-9982 or 534-5180, Email Add: info_rvti2017@yahoo.com',
    tin: '009-660-096-000',
    vatRate: 0.12
  }
};

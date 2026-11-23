/* Starter adapter for Frappe. Only Items is wired; everything else falls back to the mock
   until you map it. Set config.backend = 'frappe' in js/config.js to turn this on.

   Mapping suggestions (ERPNext standard DocTypes):
     items     -> Item (+ Bin for qty, Item Reorder child table for reorder level)
     suppliers -> Supplier
     pos       -> Purchase Order
     grns      -> Purchase Receipt (creating/submitting it updates stock for you)
     invoices  -> Sales Invoice (update_stock = 1)
     auth      -> use frappe.session.user and frappe.get_roles; no login screen needed inside Desk/www
*/
(function (R) {
  const base = () => (R.config.frappeBaseUrl || '').replace(/\/$/, '');
  async function call(method, path, body) {
    const res = await fetch(base() + path, {
      method, credentials: 'include',
      headers: { 'Content-Type': 'application/json', 'X-Frappe-CSRF-Token': window.csrf_token || (window.frappe && window.frappe.csrf_token) || '' },
      body: body ? JSON.stringify(body) : undefined
    });
    const json = await res.json().catch(() => ({}));
    if (!res.ok) throw new Error(json._error_message || json.exception || json.message || 'The server rejected the request.');
    return json;
  }
  const FIELDS = [
    'name', 'item_code', 'item_name', 'category', 'unit', 'unit_price',
    'standard_cost', 'moving_avg_cost', 'current_stock', 'reorder_level',
    'estimated_selling_cost', 'nrv', 'carrying_amount', 'write_down_amount', 'is_impaired'
  ];

  const toItem = r => ({
    code: r.item_code || r.name,
    name: r.item_name,
    category: r.category,
    unit: r.unit,
    price: r.unit_price || 0,
    cost: r.moving_avg_cost || r.standard_cost || 0,
    qty: r.current_stock || 0,
    reorder: r.reorder_level || 0,
    estSellingCost: r.estimated_selling_cost || 0,
    nrv: r.nrv || 0,
    carryingAmount: r.carrying_amount || 0,
    writeDown: r.write_down_amount || 0
  });
  const toDoc = i => ({
    item_code: i.code,
    item_name: i.name,
    category: i.category,
    unit: i.unit,
    unit_price: i.price,
    standard_cost: i.cost || 0,
    reorder_level: i.reorder || 0
  });

  R.frappeApi = Object.assign({}, R.mockApi, {
    items: {
      async list() {
        const r = await call('GET', `/api/resource/RVTI%20Item?fields=${encodeURIComponent(JSON.stringify(FIELDS))}&limit_page_length=0`);
        return (r.data || []).map(toItem);
      },
      async save(item, isNew) {
        if (isNew) await call('POST', '/api/resource/RVTI%20Item', toDoc(item));
        else await call('PUT', '/api/resource/RVTI%20Item/' + encodeURIComponent(item.code), toDoc(item));
        return item;
      },
      async remove(code) { await call('DELETE', '/api/resource/RVTI%20Item/' + encodeURIComponent(code)); },
      merge: R.mockApi.items.merge
    }
  });
})(window.RVTI);

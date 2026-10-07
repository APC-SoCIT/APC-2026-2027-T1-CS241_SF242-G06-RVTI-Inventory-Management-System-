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
  const FIELDS = ['name', 'item_name', 'item_group', 'stock_uom', 'standard_rate', 'default_supplier'];

  const toItem = r => ({
    code: r.name, name: r.item_name, category: r.item_group, unit: r.stock_uom,
    price: r.standard_rate || 0, supplier: r.default_supplier || '',
    qty: r.actual_qty || 0,       // TODO: pull from Bin (frappe.client.get_list on Bin) and merge by item_code
    reorder: r.reorder_level || 0 // TODO: read from the Item Reorder child table
  });
  const toDoc = i => ({ item_code: i.code, item_name: i.name, item_group: i.category, stock_uom: i.unit, standard_rate: i.price, default_supplier: i.supplier });

  R.frappeApi = Object.assign({}, R.mockApi, {
    items: {
      async list() {
        const r = await call('GET', `/api/resource/Item?fields=${encodeURIComponent(JSON.stringify(FIELDS))}&limit_page_length=0`);
        return r.data.map(toItem);
      },
      async save(item, isNew) {
        if (isNew) await call('POST', '/api/resource/Item', toDoc(item));
        else await call('PUT', '/api/resource/Item/' + encodeURIComponent(item.code), toDoc(item));
        return item;
      },
      async remove(code) { await call('DELETE', '/api/resource/Item/' + encodeURIComponent(code)); },
      merge: R.mockApi.items.merge
    }
  });
})(window.RVTI);

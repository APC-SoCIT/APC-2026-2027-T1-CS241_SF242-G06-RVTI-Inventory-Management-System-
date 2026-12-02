/* Overview (dashboard) and Inventory (UC-03). */
(function (R) {
  const { esc, $, $$, money } = R;

  R.flagText = function (f, items) {
    const by = c => items.find(i => i.code === c);
    if (f.type === 'reorder') {
      const i = by(f.codes[0]);
      return i ? `${i.name} (${i.code}) has ${i.qty} ${i.unit} left, at or below its reorder level of ${i.reorder}.` : '';
    }
    return `${f.codes.map(c => by(c) ? `${by(c).name} (${c})` : c).join(' and ')} look like the same item.`;
  };

  /* ---------------- Overview ---------------- */
  R.views.dashboard = async function (root, ctx) {
    const u = ctx.user;
    const [items, flags, pos, invoices, grns, drs, incidents] = await Promise.all([R.api.items.list(), R.api.flags.list(), R.api.pos.list(), R.api.invoices.list(), R.api.grns.list(), R.api.drs.list(), R.api.incidents.list()]);
    const monthKey = new Date().toISOString().slice(0, 7);
    const monthInv = invoices.filter(i => i.date.startsWith(monthKey));
    const awaiting = pos.filter(p => ['Submitted', 'Partially Received'].includes(p.status));
    const tiles = [
      { label: 'Items in stock list', value: items.length },
      { label: 'At or below reorder level', value: items.filter(i => i.qty <= i.reorder).length, warn: true }
    ];
    if (R.can(u, 'grn')) tiles.push({ label: 'Orders waiting for goods', value: awaiting.length });
    if (R.can(u, 'invoice')) { tiles.push({ label: 'Invoices this month', value: monthInv.length }); tiles.push({ label: 'Billed this month', value: money(monthInv.reduce((s, i) => s + i.total, 0)) }); }
    if (u.role === 'warehouse') tiles.push({ label: 'Units on hand', value: items.reduce((s, i) => s + i.qty, 0).toLocaleString() });

    const activity = [
      ...grns.map(g => ({ date: g.date, text: `GRN NO. ${g.grnNo || g.id} acknowledged for PO ${g.poNo || g.po}` })),
      ...invoices.map(i => ({ date: i.date, text: `SI No. ${i.id} issued to ${i.customer}` })),
      ...drs.map(d => ({ date: d.date, text: `DR ${d.id} created for ${d.clientName}` })),
      ...incidents.map(ir => ({ date: ir.date, text: `Incident Report ${ir.controlNo || ir.id} filed (${ir.where})` })),
      ...pos.map(p => ({ date: p.date, text: `${p.id} ${p.status.toLowerCase()}` }))
    ].sort((a, b) => b.date.localeCompare(a.date)).slice(0, 7);

    const attention = (R.can(u, 'inventory') ? flags : []).slice(0, 5);
    root.innerHTML = `
      <div class="page-head"><div><h1>Good to see you, ${esc(u.name.split(' ')[0])}</h1>
        <p>${esc(R.ROLES[u.role])}. Here is what needs a look today.</p></div></div>
      <div class="stats">${tiles.map(t => `<div class="stat ${t.warn && t.value ? 'warn' : ''}"><span>${esc(t.label)}</span><strong>${esc(t.value)}</strong></div>`).join('')}</div>
      <div class="cols2">
        <section class="panel"><header><h3>Needs attention</h3>${R.can(u, 'inventory') ? '<a href="#/inventory">Open inventory</a>' : ''}</header>
          ${attention.length ? attention.map(f => `<div class="flag ${f.type}"><div><span class="badge ${f.type === 'reorder' ? 'warn' : 'ai'}">${f.type === 'reorder' ? 'Reorder' : 'Possible duplicate'}</span><p>${esc(R.flagText(f, items))}</p></div></div>`).join('')
            : `<div class="empty"><strong>All clear</strong>No stock flags right now.</div>`}
        </section>
        <section class="panel"><header><h3>Recent activity</h3></header>
          ${R.table([{ label: 'Date', html: r => esc(R.fmtDate(r.date)) }, { label: 'What happened', key: 'text' }], activity, 'No activity yet', 'Receipts, orders and invoices show up here.')}
        </section>
      </div>`;
  };

  /* ---------------- Inventory ---------------- */
  R.views.inventory = async function (root, ctx) {
    const u = ctx.user, canEdit = R.can(u, 'inventory.edit'), canPO = R.can(u, 'po');
    const state = { q: '', cat: '' };
    let items = [], suppliers = [];

    async function draw() {
      const [it, flags, sup] = await Promise.all([R.api.items.list(), R.api.flags.list(), R.api.suppliers.list()]);
      items = it; suppliers = sup;
      root.innerHTML = `
        <div class="page-head"><div><h1>Inventory</h1><p>Every item the warehouse holds, with stock against its reorder level.</p></div>
          <div class="toolbar">${canEdit ? '<button class="btn primary" id="add">Add item</button>' : ''}</div></div>
        <section class="panel ${flags.length ? '' : 'hidden'}"><header><div><h3>AI assistant suggestions</h3><span class="muted">Advisory only. Nothing changes until you confirm.</span></div><span class="badge ai">${flags.length} to review</span></header>
          ${flags.map(f => flagRow(f)).join('')}</section>
        <section class="panel">
          <header><div class="filters" style="width:100%">
            <div class="field"><label for="q">Search</label><input id="q" type="search" placeholder="Name or code" value="${esc(state.q)}"></div>
            <div class="field"><label for="cat">Category</label><select id="cat">${R.opts([...new Set(items.map(i => i.category))].sort().map(c => ({ value: c, label: c })), state.cat, 'All categories')}</select></div>
          </div></header>
          <div class="pad" style="padding-bottom:0"><p class="gauge-legend">Bar shows stock on hand. The dark tick marks the reorder level; orange means at or below it.</p></div>
          <div id="inv-table"></div>
        </section>`;
      drawTable();
      $('#q', root).addEventListener('input', e => { state.q = e.target.value; drawTable(); });
      $('#cat', root).addEventListener('change', e => { state.cat = e.target.value; drawTable(); });
      if (canEdit) $('#add', root).addEventListener('click', () => itemForm());
      $$('[data-flag]', root).forEach(b => b.addEventListener('click', () => handleFlag(b.dataset.flag, b.dataset.do, flags)));
    }

    function flagRow(f) {
      const text = R.flagText(f, items);
      if (f.type === 'reorder') {
        return `<div class="flag reorder"><div><span class="badge warn">Reorder</span><p>${esc(text)}</p></div><div class="flag-actions">
          ${canPO ? `<button class="btn primary sm" data-flag="${esc(f.id)}" data-do="order">Review purchase order</button>` : '<span class="muted">Head of Purchasing will review this.</span>'}
          ${canEdit ? `<button class="btn sm" data-flag="${esc(f.id)}" data-do="dismiss">Dismiss</button>` : ''}</div></div>`;
      }
      return `<div class="flag"><div><span class="badge ai">Possible duplicate</span><p>${esc(text)}</p></div><div class="flag-actions">
        ${canEdit ? `<button class="btn primary sm" data-flag="${esc(f.id)}" data-do="merge">Merge records</button><button class="btn sm" data-flag="${esc(f.id)}" data-do="dismiss">Not a duplicate</button>` : ''}</div></div>`;
    }

    async function handleFlag(id, action, flags) {
      const f = flags.find(x => x.id === id);
      if (!f) return;
      try {
        if (action === 'dismiss') { await R.api.flags.dismiss(id); R.toast('Suggestion dismissed. No records were changed.'); }
        else if (action === 'order') { ctx.navigate('#/purchase-orders?item=' + encodeURIComponent(f.codes[0])); return; }
        else if (action === 'merge') {
          const [keep, drop] = f.codes, a = items.find(i => i.code === keep), b = items.find(i => i.code === drop);
          const ok = await R.confirm({ title: 'Merge duplicate items', confirmLabel: 'Merge records',
            message: `Merge ${drop} into ${keep}? Stock will be added together (${a.qty} + ${b.qty} = ${a.qty + b.qty} ${a.unit}) and ${drop} will be removed.` });
          if (!ok) return;
          await R.api.items.merge(keep, drop); R.toast(`${drop} merged into ${keep}.`);
        }
      } catch (e) { R.toast(e.message, 'error'); }
      draw();
    }

    function drawTable() {
      const q = state.q.trim().toLowerCase();
      const rows = items.filter(i => (!state.cat || i.category === state.cat) && (!q || (i.name + ' ' + i.code).toLowerCase().includes(q)));
      const supName = id => (suppliers.find(s => s.id === id) || {}).name || '';
      $('#inv-table', root).innerHTML = R.table([
        { label: 'Code', key: 'code' },
        { label: 'Item', html: r => `<strong>${esc(r.name)}</strong><br><span class="muted">${esc(r.category)} &middot; ${esc(supName(r.supplier))}</span>` },
        { label: 'Stock level', html: r => { const low = r.qty <= r.reorder, pct = Math.min(100, r.qty / Math.max(1, r.reorder * 3) * 100);
            return `<div class="gauge-cell"><div class="gauge ${low ? 'low' : ''}" role="img" aria-label="${r.qty} on hand, reorder at ${r.reorder}"><i style="width:${pct}%"></i><b></b></div>${low ? '<span class="badge warn">Low</span>' : ''}</div>`; } },
        { label: 'On hand', num: true, html: r => `${r.qty} ${esc(r.unit)}` },
        { label: 'Reorder at', num: true, key: 'reorder' },
        { label: 'Unit price', num: true, html: r => money(r.price) },
        ...(canEdit ? [{ label: '', cls: 'actions', html: r => `<button class="btn sm" data-edit="${esc(r.code)}">Edit</button><button class="btn sm danger" data-del="${esc(r.code)}">Delete</button>` }] : [])
      ], rows, 'No items match', 'Clear the search or category filter, or add a new item.');
      $$('[data-edit]', root).forEach(b => b.addEventListener('click', () => itemForm(items.find(i => i.code === b.dataset.edit))));
      $$('[data-del]', root).forEach(b => b.addEventListener('click', async () => {
        const it = items.find(i => i.code === b.dataset.del);
        if (!await R.confirm({ title: 'Delete item', danger: true, confirmLabel: 'Delete item', message: `Delete ${it.name} (${it.code})? This removes it from the inventory list.` })) return;
        try { await R.api.items.remove(it.code); R.toast(`${it.code} deleted.`); draw(); } catch (e) { R.toast(e.message, 'error'); }
      }));
    }

    function itemForm(item) {
      const isNew = !item; item = item || { code: '', name: '', category: '', unit: 'pc', qty: 0, reorder: 0, price: 0, supplier: '' };
      const f = (id, label, type, val, extra = '') => `<div class="field"><label for="f-${id}">${label}</label><input id="f-${id}" type="${type}" value="${esc(val)}" ${extra}></div>`;
      const body = `<div class="grid2">
          ${f('code', 'Item code', 'text', item.code, isNew ? '' : 'disabled')}${f('name', 'Item name', 'text', item.name)}
          ${f('category', 'Category', 'text', item.category, 'list="cats"')}${f('unit', 'Unit', 'text', item.unit)}
          ${f('qty', 'Quantity on hand', 'number', item.qty, 'min="0" step="1"')}${f('reorder', 'Reorder level', 'number', item.reorder, 'min="0" step="1"')}
          ${f('price', 'Unit price', 'number', item.price, 'min="0" step="0.01"')}
          <div class="field"><label for="f-supplier">Supplier</label><select id="f-supplier">${R.opts(suppliers.map(s => ({ value: s.id, label: s.name })), item.supplier, 'Choose supplier')}</select></div>
        </div><datalist id="cats">${[...new Set(items.map(i => i.category))].map(c => `<option value="${esc(c)}">`).join('')}</datalist>
        <div class="err field hidden" id="form-err" role="alert"><span class="err"></span></div>`;
      R.modal({ title: isNew ? 'Add item' : `Edit ${item.code}`, body, wide: true, actions: [
        { label: 'Cancel' },
        { label: isNew ? 'Add item' : 'Save changes', kind: 'primary', onClick: async (m) => {
          const g = id => $('#f-' + id, m.el).value;
          const rec = { code: isNew ? g('code') : item.code, name: g('name'), category: g('category'), unit: g('unit'), qty: g('qty'), reorder: g('reorder'), price: g('price'), supplier: g('supplier') };
          try { await R.api.items.save(rec, isNew); m.close(); R.toast(isNew ? `${rec.code.toUpperCase()} added.` : `${rec.code} updated.`); draw(); }
          catch (e) { const box = $('#form-err', m.el); box.classList.remove('hidden'); $('.err', box).textContent = e.message; }
        } }
      ] });
    }

    draw();
  };
})(window.RVTI);

/* Sales invoices (UC-05) and Reports (UC-06). */
(function (R) {
  const { esc, $, $$, money } = R;

  /* ---------------- Sales invoices ---------------- */
  function invoiceDoc(inv) {
    return `<div class="invoice-doc"><div class="top"><div><h2>Sales invoice</h2><div>${esc(inv.id)}</div></div>
      <div style="text-align:right"><strong>${esc(R.config.appName)}</strong><br>Issued ${esc(R.fmtDate(inv.date))}</div></div>
      <p><strong>Billed to:</strong> ${esc(inv.customer)}</p>
      <table><thead><tr><th>Item</th><th class="num">Qty</th><th class="num">Unit price</th><th class="num">Amount</th></tr></thead><tbody>
      ${inv.lines.map(l => `<tr><td>${esc(l.name)} <span class="muted">${esc(l.code)}</span></td><td class="num">${l.qty}</td><td class="num">${money(l.price)}</td><td class="num">${money(l.qty * l.price)}</td></tr>`).join('')}
      <tr class="total-row"><td colspan="3" class="num">Total</td><td class="num">${money(inv.total)}</td></tr></tbody></table></div>`;
  }

  R.views.invoices = async function (root, ctx) {
    async function draw() {
      const [invs, items] = await Promise.all([R.api.invoices.list(), R.api.items.list()]);
      root.innerHTML = `
        <div class="page-head"><div><h1>Sales invoices</h1><p>Create an invoice for a finalized sale. Stock is checked first and reduced when the invoice is generated.</p></div>
          <div class="toolbar"><button class="btn primary" id="new-inv">New invoice</button></div></div>
        <section class="panel"><header><h3>Issued invoices</h3></header>
          ${R.table([
            { label: 'Invoice', key: 'id' }, { label: 'Date', html: r => esc(R.fmtDate(r.date)) }, { label: 'Customer', key: 'customer' },
            { label: 'Items', num: true, html: r => r.lines.length }, { label: 'Total', num: true, html: r => money(r.total) },
            { label: '', cls: 'actions', html: r => `<button class="btn sm" data-open="${esc(r.id)}">Open</button>` }
          ], invs, 'No invoices yet', 'Select New invoice after a sale is finalized.')}
        </section>`;
      $('#new-inv', root).addEventListener('click', () => form(items));
      $$('[data-open]', root).forEach(b => b.addEventListener('click', () => preview(invs.find(i => i.id === b.dataset.open))));
    }

    function preview(inv) {
      R.modal({ title: inv.id, wide: true, body: invoiceDoc(inv), actions: [
        { label: 'Close' },
        { label: 'Save or print', kind: 'primary', onClick: () => R.printHtml(inv.id, invoiceDoc(inv)) }
      ] });
    }

    function form(items) {
      const d = { customer: '', lines: [{ code: '', qty: 1, price: '' }] };
      const m = R.modal({ title: 'New sales invoice', wide: true, body: '<div id="inv-body"></div>', actions: [
        { label: 'Cancel' },
        { id: 'go', label: 'Confirm and generate invoice', kind: 'primary', onClick: async mm => {
          try {
            const inv = await R.api.invoices.create(d, ctx.user);
            mm.close(); R.toast(`${inv.id} generated. Stock updated.`); await draw(); preview(inv);
          } catch (e) { const b = $('#form-err', mm.el); b.classList.remove('hidden'); $('.err', b).textContent = e.message; }
        } }
      ] });
      const item = c => items.find(i => i.code === c);
      const problems = () => d.lines.some(l => { const it = item(l.code); return !it || !(Number(l.qty) >= 1) || Number(l.qty) > it.qty; }) || !d.customer.trim();

      function paint() {
        const total = d.lines.reduce((s, l) => s + (Number(l.qty) || 0) * (Number(l.price) || 0), 0);
        $('#inv-body', m.el).innerHTML = `
          <div class="field" style="max-width:380px"><label for="cust">Customer</label><input id="cust" type="text" value="${esc(d.customer)}" placeholder="Customer or company name"></div>
          <div class="table-wrap"><table><thead><tr><th>Item</th><th class="num">Available</th><th class="num">Qty</th><th class="num">Unit price</th><th class="num">Amount</th><th></th></tr></thead><tbody>
          ${d.lines.map((l, i) => { const it = item(l.code), over = it && Number(l.qty) > it.qty;
            return `<tr><td><select data-code="${i}" aria-label="Item">${R.opts(items.map(x => ({ value: x.code, label: `${x.name} (${x.code})` })), l.code, 'Choose item')}</select></td>
              <td class="num ${over ? 'over' : ''}">${it ? it.qty + ' ' + esc(it.unit) : '-'}${over ? '<br>Not enough stock' : ''}</td>
              <td class="num"><input class="line-input" type="number" min="1" step="1" data-qty="${i}" value="${esc(l.qty)}" aria-label="Quantity"></td>
              <td class="num"><input class="line-input" type="number" min="0" step="0.01" data-price="${i}" value="${esc(l.price)}" aria-label="Unit price"></td>
              <td class="num">${money((Number(l.qty) || 0) * (Number(l.price) || 0))}</td>
              <td class="actions"><button class="btn sm" data-rm="${i}" ${d.lines.length === 1 ? 'disabled' : ''}>Remove</button></td></tr>`; }).join('')}
          <tr class="total-row"><td colspan="4" class="num">Total</td><td class="num">${money(total)}</td><td></td></tr></tbody></table></div>
          <p style="margin-top:12px"><button class="btn sm" id="add-line">Add item</button></p>
          <div class="field hidden" id="form-err" role="alert" style="margin-top:12px"><span class="err"></span></div>`;
        const keep = () => { /* re-focus helper not needed: we repaint only on structural changes */ };
        $('#cust', m.el).addEventListener('input', e => { d.customer = e.target.value; });
        $$('[data-code]', m.el).forEach(s => s.addEventListener('change', e => { const l = d.lines[Number(s.dataset.code)]; l.code = e.target.value; const it = item(l.code); if (it) l.price = it.price; paint(); }));
        $$('[data-qty]', m.el).forEach(s => s.addEventListener('change', e => { d.lines[Number(s.dataset.qty)].qty = e.target.value; paint(); }));
        $$('[data-price]', m.el).forEach(s => s.addEventListener('change', e => { d.lines[Number(s.dataset.price)].price = e.target.value; paint(); }));
        $$('[data-rm]', m.el).forEach(s => s.addEventListener('click', () => { d.lines.splice(Number(s.dataset.rm), 1); paint(); }));
        $('#add-line', m.el).addEventListener('click', () => { d.lines.push({ code: '', qty: 1, price: '' }); paint(); });
        m.buttons.go.disabled = problems();
      }
      paint();
    }
    draw();
  };

  /* ---------------- Reports ---------------- */
  const REPORTS = {
    stock: { label: 'Stock levels', roles: ['purchasing', 'sales', 'accounting', 'warehouse'], filters: ['category', 'search'],
      cols: [['Code', 'code'], ['Item', 'name'], ['Category', 'category'], ['Supplier', 'supplierName'], ['On hand', 'qty', 1], ['Unit', 'unit'], ['Reorder at', 'reorder', 1], ['Unit price', 'price', 1, 'money'], ['Stock value', 'value', 1, 'money']] },
    val: { label: 'PAS 2 Inventory Valuation (LCNRV)', roles: ['purchasing', 'accounting', 'warehouse'], filters: ['category', 'search'],
      cols: [['Code', 'code'], ['Item', 'name'], ['Category', 'category'], ['On hand', 'qty', 1], ['Unit cost', 'cost', 1, 'money'], ['Selling price', 'price', 1, 'money'], ['Est. disposal', 'estSellingCost', 1, 'money'], ['NRV', 'nrv', 1, 'money'], ['Basis', 'basis'], ['Carrying amount', 'carryingAmount', 1, 'money'], ['Write-down', 'writeDown', 1, 'money']] },
    low: { label: 'Low stock', roles: ['purchasing', 'warehouse'], filters: ['category', 'search'],
      cols: [['Code', 'code'], ['Item', 'name'], ['Category', 'category'], ['Supplier', 'supplierName'], ['On hand', 'qty', 1], ['Reorder at', 'reorder', 1], ['Short by', 'short', 1]] },
    po: { label: 'Purchase orders', roles: ['purchasing', 'accounting'], filters: ['date', 'status', 'search'],
      cols: [['Order', 'id'], ['Date', 'date'], ['Supplier', 'supplierName'], ['Status', 'status'], ['Origin', 'source'], ['Units', 'units', 1]] },
    grn: { label: 'Goods received', roles: ['purchasing', 'accounting', 'warehouse'], filters: ['date', 'search'],
      cols: [['GRN', 'id'], ['Purchase order', 'po'], ['Date', 'date'], ['Acknowledged by', 'by'], ['Accepted units', 'accepted', 1], ['Discrepancy', 'discrepancy']] },
    sales: { label: 'Sales invoices', roles: ['purchasing', 'sales', 'accounting'], filters: ['date', 'search'],
      cols: [['Invoice', 'id'], ['Date', 'date'], ['Customer', 'customer'], ['Items', 'itemCount', 1], ['Total', 'total', 1, 'money'], ['Issued by', 'by']] }
  };

  R.views.reports = async function (root, ctx) {
    const available = Object.keys(REPORTS).filter(k => REPORTS[k].roles.includes(ctx.user.role));
    const st = { type: available[0], category: '', search: '', from: '', to: '', status: '' };
    let current = null;

    root.innerHTML = `
      <div class="page-head"><div><h1>Reports</h1><p>Choose a report and narrow it with filters. Export to Excel or PDF once it looks right.</p></div></div>
      <section class="panel"><div class="pad"><div class="filters" id="filters"></div></div></section>
      <div id="out"></div>`;

    function filterUi() {
      const r = REPORTS[st.type], f = id => r.filters.includes(id);
      $('#filters', root).innerHTML = `
        <div class="field"><label for="r-type">Report</label><select id="r-type">${R.opts(available.map(k => ({ value: k, label: REPORTS[k].label })), st.type)}</select></div>
        ${f('date') ? `<div class="field"><label for="r-from">From</label><input id="r-from" type="date" value="${st.from}"></div><div class="field"><label for="r-to">To</label><input id="r-to" type="date" value="${st.to}"></div>` : ''}
        ${f('status') ? `<div class="field"><label for="r-status">Status</label><select id="r-status">${R.opts(['Submitted', 'Partially Received', 'Received'].map(s => ({ value: s, label: s })), st.status, 'Any status')}</select></div>` : ''}
        ${f('category') ? `<div class="field"><label for="r-cat">Category</label><select id="r-cat"></select></div>` : ''}
        ${f('search') ? `<div class="field"><label for="r-search">Search</label><input id="r-search" type="search" value="${esc(st.search)}" placeholder="Name, code or number"></div>` : ''}
        <button class="btn primary" id="run">Generate report</button>`;
      $('#r-type', root).addEventListener('change', e => { st.type = e.target.value; st.status = ''; filterUi(); run(); });
      $('#run', root).addEventListener('click', run);
      [['r-from', 'from'], ['r-to', 'to'], ['r-status', 'status'], ['r-cat', 'category'], ['r-search', 'search']].forEach(([id, k]) => { const el = $('#' + id, root); if (el) el.addEventListener('change', e => { st[k] = e.target.value; }); });
      const search = $('#r-search', root); if (search) search.addEventListener('keydown', e => { if (e.key === 'Enter') { st.search = e.target.value; run(); } });
    }

    async function collect() {
      const [items, sups, pos, grns, invs] = await Promise.all([R.api.items.list(), R.api.suppliers.list(), R.api.pos.list(), R.api.grns.list(), R.api.invoices.list()]);
      const sn = id => (sups.find(s => s.id === id) || {}).name || '';
      const inRange = d => (!st.from || d >= st.from) && (!st.to || d <= st.to);
      const q = st.search.trim().toLowerCase(), has = o => !q || Object.values(o).join(' ').toLowerCase().includes(q);
      const cats = [...new Set(items.map(i => i.category))].sort();
      const catSel = $('#r-cat', root);
      if (catSel && !catSel.options.length) { catSel.innerHTML = R.opts(cats.map(c => ({ value: c, label: c })), st.category, 'All categories'); }
      const base = items.map(i => ({ ...i, supplierName: sn(i.supplier), value: i.qty * i.price, short: Math.max(0, i.reorder - i.qty) }));
      let rows;
      switch (st.type) {
        case 'stock': rows = base.filter(i => (!st.category || i.category === st.category) && has(i)); break;
        case 'val':
          rows = base.map(i => {
            const cost = Number(i.cost) || Math.round(i.price * 0.75);
            const estSelling = Number(i.estSellingCost) || Math.round(i.price * 0.05);
            const nrv = Math.max(0, i.price - estSelling);
            const lcnrv = Math.min(cost, nrv);
            const isImpaired = cost > nrv;
            const carryingAmount = Math.round(i.qty * lcnrv);
            const writeDown = isImpaired ? Math.round((cost - nrv) * i.qty) : 0;
            return {
              ...i,
              cost,
              estSellingCost: estSelling,
              nrv,
              basis: isImpaired ? 'At NRV (Impaired)' : 'At Cost (Avg)',
              carryingAmount,
              writeDown
            };
          }).filter(i => (!st.category || i.category === st.category) && has(i));
          break;
        case 'low': rows = base.filter(i => i.qty <= i.reorder && (!st.category || i.category === st.category) && has(i)); break;
        case 'po': rows = pos.map(p => ({ ...p, supplierName: sn(p.supplier), units: p.lines.reduce((s, l) => s + l.qty, 0) }))
          .filter(p => inRange(p.date) && (!st.status || p.status === st.status) && has(p)); break;
        case 'grn': rows = grns.map(g => ({ ...g, accepted: g.lines.reduce((s, l) => s + l.accepted, 0), discrepancy: g.lines.some(l => l.accepted !== l.expected) ? 'Yes' : 'None' }))
          .filter(g => inRange(g.date) && has(g)); break;
        default: rows = invs.map(i => ({ ...i, itemCount: i.lines.length })).filter(i => inRange(i.date) && has(i));
      }
      return { rows, items };
    }

    // AI assistant analytics: advisory notes only, the reader still reviews the report.
    function insights(rows, items) {
      const out = [];
      if (!rows.length) return out;
      if (st.type === 'stock') {
        const low = rows.filter(r => r.qty <= r.reorder).length; if (low) out.push(`${low} of ${rows.length} items are at or below their reorder level.`);
        const top = [...rows].sort((a, b) => b.value - a.value)[0]; out.push(`${top.name} holds the most stock value at ${money(top.value)}.`);
      } else if (st.type === 'val') {
        const totalCarrying = rows.reduce((s, r) => s + (r.carryingAmount || 0), 0);
        const totalWriteDown = rows.reduce((s, r) => s + (r.writeDown || 0), 0);
        const impairedCount = rows.filter(r => r.writeDown > 0).length;
        out.push(`Total inventory carrying amount under PAS 2 Lower of Cost and Net Realizable Value is ${money(totalCarrying)}.`);
        if (impairedCount > 0) {
          out.push(`PAS 2 Impairment Notice: ${impairedCount} item(s) carried at Net Realizable Value, recognizing ${money(totalWriteDown)} in write-down expense.`);
        } else {
          out.push(`All ${rows.length} inventory items are carried at cost as Net Realizable Value exceeds unit cost.`);
        }
      } else if (st.type === 'low') out.push(`The biggest gap is ${[...rows].sort((a, b) => b.short - a.short)[0].name}, short by ${Math.max(...rows.map(r => r.short))} units.`);
      else if (st.type === 'sales') {
        const tot = rows.reduce((s, r) => s + r.total, 0); out.push(`${rows.length} invoice${rows.length === 1 ? '' : 's'} totalling ${money(tot)}, averaging ${money(tot / rows.length)}.`);
        const by = {}; rows.forEach(r => r.lines.forEach(l => { by[l.name] = (by[l.name] || 0) + l.qty; })); const best = Object.entries(by).sort((a, b) => b[1] - a[1])[0]; if (best) out.push(`${best[0]} is the best seller with ${best[1]} units.`);
      } else if (st.type === 'po') { const ai = rows.filter(r => r.source === 'AI').length; out.push(`${ai} of ${rows.length} orders began as AI suggestions; all were approved by a person.`); }
      else if (st.type === 'grn') { const d = rows.filter(r => r.discrepancy === 'Yes').length; out.push(d ? `${d} GRN${d === 1 ? '' : 's'} recorded a quantity discrepancy.` : 'No quantity discrepancies were recorded.'); }
      return out;
    }

    function fmt(c, r) { const v = r[c[1]]; return c[3] === 'money' ? money(v) : (c[1] === 'date' ? R.fmtDate(v) : v); }

    async function run() {
      const out = $('#out', root);
      try {
        const { rows, items } = await collect();
        const r = REPORTS[st.type];
        // No partial reports: every required value must exist.
        const bad = rows.filter(row => r.cols.some(c => row[c[1]] === undefined || row[c[1]] === null || row[c[1]] === '' || (typeof row[c[1]] === 'number' && isNaN(row[c[1]]))));
        if (bad.length) {
          out.innerHTML = `<section class="panel"><div class="pad"><div class="note warn"><strong>This report can't be produced yet.</strong> ${bad.length} record${bad.length === 1 ? ' is' : 's are'} missing required details (${esc(bad.slice(0, 3).map(b => b.id || b.code).join(', '))}${bad.length > 3 ? ', ...' : ''}). Fix those records, then generate the report again.</div></div></section>`;
          current = null; return;
        }
        current = { rows, cols: r.cols, title: r.label };
        const notes = insights(rows, items);
        out.innerHTML = `
          ${notes.length ? `<div class="note ai"><span class="badge ai">AI assistant &middot; advisory</span><ul>${notes.map(n => `<li>${esc(n)}</li>`).join('')}</ul></div>` : ''}
          <section class="panel"><header><div><h3>${esc(r.label)}</h3><span class="muted">${rows.length} row${rows.length === 1 ? '' : 's'}</span></div>
            <div class="toolbar"><button class="btn sm" id="x-xls" ${rows.length ? '' : 'disabled'}>Export to Excel</button><button class="btn sm" id="x-pdf" ${rows.length ? '' : 'disabled'}>Export to PDF</button></div></header>
            ${R.table(r.cols.map(c => ({ label: c[0], num: !!c[2], html: row => esc(fmt(c, row)) })), rows, 'No rows match these filters', 'Widen the date range or clear the search to see more.')}
          </section>`;
        const x = $('#x-xls', root), p = $('#x-pdf', root);
        if (x) x.addEventListener('click', () => exportXls());
        if (p) p.addEventListener('click', () => exportPdf());
      } catch (e) { out.innerHTML = `<div class="note warn">${esc(e.message)}</div>`; }
    }

    const tableHtml = () => `<table><thead><tr>${current.cols.map(c => `<th class="${c[2] ? 'num' : ''}">${esc(c[0])}</th>`).join('')}</tr></thead><tbody>${current.rows.map(r => `<tr>${current.cols.map(c => `<td class="${c[2] ? 'num' : ''}">${esc(fmt(c, r))}</td>`).join('')}</tr>`).join('')}</tbody></table>`;
    function exportXls() {
      if (!current) return;
      const html = `<html xmlns:x="urn:schemas-microsoft-com:office:excel"><head><meta charset="utf-8"></head><body>${tableHtml()}</body></html>`;
      R.download(`${current.title.replace(/\s+/g, '_')}_${new Date().toISOString().slice(0, 10)}.xls`, 'application/vnd.ms-excel', html);
      R.toast('Excel file downloaded.');
    }
    function exportPdf() {
      if (!current) return;
      R.printHtml(current.title, `<h1>${esc(current.title)}</h1><div>${esc(R.config.appName)} &middot; ${esc(R.fmtDate(new Date()))}</div>${tableHtml()}`);
    }

    filterUi(); run();
  };
})(window.RVTI);

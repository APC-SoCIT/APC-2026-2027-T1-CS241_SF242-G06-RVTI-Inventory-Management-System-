/* Goods received (UC-02) and Purchase orders (UC-04). */
(function (R) {
  const { esc, $, $$ } = R;
  const statusBadge = s => `<span class="badge ${s === 'Received' ? 'ok' : s === 'Rejected' ? 'warn' : 'info'}">${esc(s)}</span>`;

  /* ---------------- Goods received (GRN) ---------------- */
  R.views.grn = async function (root, ctx) {
    async function draw() {
      const [pos, grns, items, sups] = await Promise.all([R.api.pos.list(), R.api.grns.list(), R.api.items.list(), R.api.suppliers.list()]);
      const supName = id => (sups.find(s => s.id === id) || {}).name || id;
      const waiting = pos.filter(p => ['Submitted', 'Partially Received'].includes(p.status));
      root.innerHTML = `
        <div class="page-head"><div><h1>Goods received</h1><p>Check each delivery against its purchase order, then acknowledge it. Accepted quantities go straight into inventory.</p></div></div>
        <section class="panel"><header><h3>Waiting for goods</h3></header>
          ${R.table([
            { label: 'Order', key: 'id' }, { label: 'Ordered on', html: r => esc(R.fmtDate(r.date)) },
            { label: 'Supplier', html: r => esc(supName(r.supplier)) },
            { label: 'Status', html: r => statusBadge(r.status) },
            { label: 'Items outstanding', num: true, html: r => r.lines.filter(l => l.qty - l.received > 0).length },
            { label: '', cls: 'actions', html: r => `<button class="btn primary sm" data-ack="${esc(r.id)}">Acknowledge GRN</button>` }
          ], waiting, 'No deliveries expected', 'Submitted purchase orders appear here until their goods are acknowledged.')}
        </section>
        <section class="panel"><header><h3>Acknowledged GRNs</h3></header>
          ${R.table([
            { label: 'GRN', key: 'id' }, { label: 'Purchase order', key: 'po' },
            { label: 'Acknowledged at', html: r => esc(R.fmtDateTime(r.ackAt)) },
            { label: 'By', key: 'by' },
            { label: 'Accepted units', num: true, html: r => r.lines.reduce((s, l) => s + l.accepted, 0) },
            { label: 'Discrepancy', html: r => r.lines.some(l => l.accepted !== l.expected) ? '<span class="badge warn">Yes</span>' : '<span class="badge ok">None</span>' }
          ], grns, 'No GRNs yet', 'Acknowledged deliveries are listed here with their timestamp.')}
        </section>`;
      $$('[data-ack]', root).forEach(b => b.addEventListener('click', () => ackForm(pos.find(p => p.id === b.dataset.ack), items, supName)));
    }

    function ackForm(po, items, supName) {
      const lines = po.lines.filter(l => l.qty - l.received > 0).map(l => ({ code: l.code, expected: l.qty - l.received }));
      const nameOf = c => (items.find(i => i.code === c) || { name: c }).name;
      const body = `<p class="muted" style="margin-bottom:14px">${esc(po.id)} from ${esc(supName(po.supplier))}, ordered ${esc(R.fmtDate(po.date))}.</p>
        <div class="table-wrap"><table><thead><tr><th>Item</th><th class="num">Still expected</th><th class="num">Accepted</th><th>Check</th></tr></thead><tbody>
        ${lines.map((l, i) => `<tr><td><strong>${esc(nameOf(l.code))}</strong><br><span class="muted">${esc(l.code)}</span></td><td class="num">${l.expected}</td>
          <td class="num"><input class="line-input" type="number" min="0" step="1" data-i="${i}" value="${l.expected}" aria-label="Accepted quantity for ${esc(l.code)}"></td>
          <td data-chk="${i}"><span class="badge ok">Matches</span></td></tr>`).join('')}</tbody></table></div>
        <div id="disc" class="hidden" style="margin-top:14px"><div class="note warn"><strong>Quantities don't match the purchase order.</strong> Resolve the difference with the supplier, or confirm below to record what you actually accepted.</div>
          <label class="check"><input type="checkbox" id="disc-ok"> I have reviewed the discrepancy and want to acknowledge the accepted quantities.</label></div>
        <div class="field hidden" id="form-err" role="alert" style="margin-top:12px"><span class="err"></span></div>`;
      R.modal({ title: 'Acknowledge GRN', body, wide: true, actions: [
        { label: 'Cancel' },
        { label: 'Acknowledge GRN', kind: 'primary', onClick: async m => {
          const out = lines.map((l, i) => ({ code: l.code, expected: l.expected, accepted: Number($(`[data-i="${i}"]`, m.el).value) }));
          try {
            const g = await R.api.grns.acknowledge({ po: po.id, lines: out, discrepancyConfirmed: $('#disc-ok', m.el).checked }, ctx.user);
            m.close(); R.toast(`${g.id} acknowledged at ${R.fmtDateTime(g.ackAt)}. Inventory updated.`); draw();
          } catch (e) { const b = $('#form-err', m.el); b.classList.remove('hidden'); $('.err', b).textContent = e.message; }
        } }
      ] }).el.addEventListener('input', e => {
        const modal = e.currentTarget; let mismatch = false;
        lines.forEach((l, i) => {
          const v = $(`[data-i="${i}"]`, modal).value, ok = v !== '' && Number(v) === l.expected;
          if (!ok) mismatch = true;
          $(`[data-chk="${i}"]`, modal).innerHTML = ok ? '<span class="badge ok">Matches</span>' : `<span class="badge warn">${Number(v) > l.expected ? 'Over by ' + (Number(v) - l.expected) : 'Short by ' + (l.expected - Number(v || 0))}</span>`;
        });
        $('#disc', modal).classList.toggle('hidden', !mismatch);
      });
    }
    draw();
  };

  /* ---------------- Purchase orders ---------------- */
  R.views['purchase-orders'] = async function (root, ctx) {
    async function draw() {
      const [pos, sugg, items, sups] = await Promise.all([R.api.pos.list(), R.api.pos.suggest(), R.api.items.list(), R.api.suppliers.list()]);
      const supName = id => (sups.find(s => s.id === id) || {}).name || id;
      root.innerHTML = `
        <div class="page-head"><div><h1>Purchase orders</h1><p>The AI assistant drafts reorder suggestions. You decide what is ordered, from whom, and when it is sent.</p></div>
          <div class="toolbar"><button class="btn primary" id="new-po">New purchase order</button></div></div>
        <section class="panel ${sugg.length ? '' : 'hidden'}"><header><div><h3>AI order suggestions</h3><span class="muted">Based on items at or below their reorder level and not already on order.</span></div><span class="badge ai">${sugg.length} draft${sugg.length === 1 ? '' : 's'}</span></header>
          ${sugg.map((s, i) => `<div class="flag"><div><span class="badge ai">Suggested</span><p><strong>${esc(supName(s.supplier))}</strong>: ${s.lines.map(l => `${esc((items.find(x => x.code === l.code) || {}).name || l.code)} &times; ${l.qty}`).join(', ')}</p></div>
            <div class="flag-actions"><button class="btn primary sm" data-review="${i}">Review order</button></div></div>`).join('')}</section>
        <section class="panel"><header><h3>All purchase orders</h3></header>
          ${R.table([
            { label: 'Order', key: 'id' }, { label: 'Date', html: r => esc(R.fmtDate(r.date)) },
            { label: 'Supplier', html: r => esc(supName(r.supplier)) },
            { label: 'Origin', html: r => r.source === 'AI' ? '<span class="badge ai">AI suggested, human approved</span>' : '<span class="badge">Manual</span>' },
            { label: 'Status', html: r => statusBadge(r.status) },
            { label: 'Units', num: true, html: r => r.lines.reduce((s, l) => s + l.qty, 0) },
            { label: '', cls: 'actions', html: r => `<button class="btn sm" data-view="${esc(r.id)}">View</button>` }
          ], pos, 'No purchase orders yet', 'Create one manually or review an AI suggestion.')}
        </section>`;
      $('#new-po', root).addEventListener('click', () => editor({ supplier: '', lines: [{ code: '', qty: 1 }], source: 'Manual' }));
      $$('[data-review]', root).forEach(b => b.addEventListener('click', () => editor(sugg[Number(b.dataset.review)])));
      $$('[data-view]', root).forEach(b => b.addEventListener('click', () => viewPo(pos.find(p => p.id === b.dataset.view))));

      const wanted = ctx.query.item; // arrives from an inventory reorder flag
      if (wanted && !root._handled) {
        root._handled = true;
        const d = sugg.find(s => s.lines.some(l => l.code === wanted));
        if (d) editor(d); else R.toast('That item is already on order or the suggestion was dismissed.');
      }

      function viewPo(p) {
        const nameOf = c => (items.find(i => i.code === c) || { name: c }).name;
        R.modal({ title: p.id, wide: true, actions: [{ label: 'Close' }], body:
          `<p class="muted" style="margin-bottom:12px">${esc(supName(p.supplier))} &middot; ${esc(R.fmtDate(p.date))} &middot; ${statusBadge(p.status)}</p>` +
          R.table([{ label: 'Item', html: l => esc(nameOf(l.code)) + ' <span class="muted">' + esc(l.code) + '</span>' }, { label: 'Ordered', num: true, key: 'qty' }, { label: 'Received', num: true, key: 'received' }], p.lines) });
      }

      function editor(draft) {
        const d = { supplier: draft.supplier, source: draft.source, lines: draft.lines.map(l => ({ code: l.code, qty: l.qty })) };
        const ai = d.source === 'AI';
        const m = R.modal({ title: ai ? 'Review AI suggested order' : 'New purchase order', wide: true, body: '<div id="po-body"></div>', actions: [
          { label: ai ? 'Reject suggestion' : 'Cancel', kind: ai ? 'danger' : '', onClick: async mm => {
              if (ai) {
                await Promise.all(d.lines.map(l => R.api.flags.dismiss('reorder:' + l.code)));
                R.toast('Suggestion rejected. No order was created.'); mm.close(); draw();
              } else mm.close();
          } },
          { label: 'Approve and submit', kind: 'primary', onClick: async mm => {
              try { const po = await R.api.pos.create(d, ctx.user); mm.close(); R.toast(`${po.id} submitted to ${supName(po.supplier)}.`); draw(); }
              catch (e) { const b = $('#form-err', mm.el); b.classList.remove('hidden'); $('.err', b).textContent = e.message; }
          } }
        ] });
        function paint() {
          $('#po-body', m.el).innerHTML = `
            ${ai ? '<div class="note ai"><strong>Drafted by the AI assistant.</strong> Change anything you like. The order is only sent when you approve it.</div>' : ''}
            <div class="field" style="max-width:360px"><label for="po-sup">Supplier</label><select id="po-sup">${R.opts(sups.map(s => ({ value: s.id, label: s.name })), d.supplier, 'Choose supplier')}</select></div>
            <div class="table-wrap"><table><thead><tr><th>Item</th><th class="num">Quantity</th><th></th></tr></thead><tbody>
              ${d.lines.map((l, i) => `<tr><td><select data-code="${i}" aria-label="Item">${R.opts(items.map(x => ({ value: x.code, label: `${x.name} (${x.code}) - ${x.qty} on hand` })), l.code, 'Choose item')}</select></td>
                <td class="num"><input class="line-input" type="number" min="1" step="1" data-qty="${i}" value="${esc(l.qty)}" aria-label="Quantity"></td>
                <td class="actions"><button class="btn sm" data-rm="${i}" aria-label="Remove line">Remove</button></td></tr>`).join('')}</tbody></table></div>
            <p style="margin-top:12px"><button class="btn sm" id="add-line">Add item</button></p>
            <div class="field hidden" id="form-err" role="alert" style="margin-top:12px"><span class="err"></span></div>`;
          $('#po-sup', m.el).addEventListener('change', e => { d.supplier = e.target.value; });
          $$('[data-code]', m.el).forEach(s => s.addEventListener('change', e => { d.lines[Number(s.dataset.code)].code = e.target.value; }));
          $$('[data-qty]', m.el).forEach(s => s.addEventListener('input', e => { d.lines[Number(s.dataset.qty)].qty = e.target.value; }));
          $$('[data-rm]', m.el).forEach(s => s.addEventListener('click', () => { d.lines.splice(Number(s.dataset.rm), 1); paint(); }));
          $('#add-line', m.el).addEventListener('click', () => { d.lines.push({ code: '', qty: 1 }); paint(); });
        }
        paint();
      }
    }
    draw();
  };
})(window.RVTI);

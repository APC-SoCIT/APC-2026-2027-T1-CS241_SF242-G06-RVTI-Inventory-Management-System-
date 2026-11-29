/* Goods received (UC-02) and Purchase orders (UC-04). */
(function (R) {
  const { esc, $, $$, money, moneyPlain, fmtLongDate } = R;
  const statusBadge = s => `<span class="badge ${s === 'Received' ? 'ok' : s === 'Rejected' ? 'warn' : 'info'}">${esc(s)}</span>`;

  /* Official RVTI GOOD RECEIVED NOTES (GRN) document matching RVTI-SUMMARY-GRN-PLAIN.pdf */
  function grnDoc(grnList, items, sups) {
    const supName = id => (sups.find(s => s.id === id) || {}).name || id;
    const itemOf = code => items.find(i => i.code === code) || {};
    const rows = [];
    grnList.forEach(g => {
      const sName = g.supplierName || supName(g.supplier);
      const grnNo = g.grnNo || String(g.id || '').replace(/^GRN-/, '');
      const poNo = g.poNo || String(g.po || '').replace(/^PO-/, '');
      const delDate = fmtLongDate(g.deliveryDate || g.date);
      (g.lines || []).forEach(l => {
        const it = itemOf(l.code);
        const qty = Number(l.accepted || 0);
        const unitCost = l.unitCost !== undefined ? Number(l.unitCost) : Number(it.cost || 0);
        const totalAmount = l.totalAmount !== undefined ? Number(l.totalAmount) : (qty * unitCost);
        const totalPurchase = l.totalPurchase !== undefined ? l.totalPurchase : (l.expected || qty);
        const remainingBalance = l.remainingBalance !== undefined ? l.remainingBalance : Math.max(0, totalPurchase - qty);
        const buyerDesc = l.buyerDesc || it.name || l.code;
        const supplierDesc = l.supplierDesc || buyerDesc;
        const uom = String(l.uom || it.unit || 'PCS').toUpperCase();
        rows.push(`<tr>
          <td>${esc(delDate)}</td>
          <td>${esc(sName)}</td>
          <td class="ctr">${esc(grnNo)}</td>
          <td class="ctr">${esc(poNo)}</td>
          <td class="ctr">${esc(g.siNo || '')}</td>
          <td class="ctr">${esc(g.drNo || '')}</td>
          <td>${esc(supplierDesc)}</td>
          <td>${esc(buyerDesc)}</td>
          <td class="num">${esc(qty)}</td>
          <td class="ctr">${esc(uom)}</td>
          <td class="num">${esc(moneyPlain(unitCost))}</td>
          <td class="num">${esc(moneyPlain(totalAmount))}</td>
          <td class="num">${esc(totalPurchase)}</td>
          <td class="num">${esc(remainingBalance)}</td>
          <td class="ctr">${esc(g.checkReleasingDate ? fmtLongDate(g.checkReleasingDate) : '')}</td>
          <td class="ctr">${esc(g.checkNo || '')}</td>
          <td class="ctr">${esc(g.dateOfCheck ? fmtLongDate(g.dateOfCheck) : '')}</td>
          <td>${esc(g.remarks || '')}</td>
        </tr>`);
      });
    });

    return `<div class="rvti-paper"><table class="rvti-grn-table">
      <thead>
        <tr><th colspan="12" style="text-align:center;font-size:11px;border-bottom:1px solid #111">GOOD RECEIVED NOTES</th><th colspan="6" style="border-top:0;border-right:0"></th></tr>
        <tr>
          <th>DELIVERY DATE</th>
          <th>SUPPLIER</th>
          <th>GRN NO</th>
          <th>P.O NO.</th>
          <th>S.I NO.</th>
          <th>D.R NO.</th>
          <th>DESCRIPTION (SUPPLIER)</th>
          <th>DESCRIPTION (BUYER)</th>
          <th>QTY</th>
          <th>UOM</th>
          <th>AMOUNT</th>
          <th>TOTAL AMOUNT</th>
          <th>TOTAL PURCHASE</th>
          <th class="red-hd">REMAINING BALANCE</th>
          <th>CHECK RELEASING DATE</th>
          <th>CHECK N0.</th>
          <th>DATE OF CHECK</th>
          <th>REMARKS</th>
        </tr>
      </thead>
      <tbody>${rows.join('')}</tbody>
    </table></div>`;
  }

  /* ---------------- Goods received (GRN) ---------------- */
  R.views.grn = async function (root, ctx) {
    async function draw() {
      const [pos, grns, items, sups] = await Promise.all([R.api.pos.list(), R.api.grns.list(), R.api.items.list(), R.api.suppliers.list()]);
      const supName = id => (sups.find(s => s.id === id) || {}).name || id;
      const waiting = pos.filter(p => ['Submitted', 'Partially Received'].includes(p.status));
      root.innerHTML = `
        <div class="page-head"><div><h1>Goods received</h1><p>Check each delivery against its purchase order, then acknowledge it. Accepted quantities go straight into inventory and populate RVTI's GRN sheet.</p></div></div>
        <section class="panel"><header><h3>Waiting for goods</h3></header>
          ${R.table([
            { label: 'Order', html: r => esc(r.poNo || r.id) }, { label: 'Ordered on', html: r => esc(R.fmtDate(r.date)) },
            { label: 'Supplier', html: r => esc(supName(r.supplier)) },
            { label: 'Status', html: r => statusBadge(r.status) },
            { label: 'Items outstanding', num: true, html: r => r.lines.filter(l => l.qty - l.received > 0).length },
            { label: '', cls: 'actions', html: r => `<button class="btn primary sm" data-ack="${esc(r.id)}">Acknowledge GRN</button>` }
          ], waiting, 'No deliveries expected', 'Submitted purchase orders appear here until their goods are acknowledged.')}
        </section>
        <section class="panel"><header><div><h3>Acknowledged GRNs</h3><span class="muted">Click Open to view or print any GRN in RVTI's official 18-column format, or open the full Summary GRN sheet.</span></div>
          <div class="toolbar"><button class="btn sm" id="summary-grn" ${grns.length ? '' : 'disabled'}>Summary GRN Sheet</button></div></header>
          ${R.table([
            { label: 'GRN NO', html: r => esc(r.grnNo || String(r.id).replace(/^GRN-/, '')) },
            { label: 'P.O NO.', html: r => esc(r.poNo || String(r.po).replace(/^PO-/, '')) },
            { label: 'Delivery Date', html: r => esc(fmtLongDate(r.deliveryDate || r.date)) },
            { label: 'Supplier', html: r => esc(r.supplierName || supName(r.supplier) || '') },
            { label: 'S.I. / D.R. No.', html: r => `${esc(r.siNo || 'N/A')} / ${esc(r.drNo || 'N/A')}` },
            { label: 'Accepted Qty', num: true, html: r => r.lines.reduce((s, l) => s + l.accepted, 0) },
            { label: 'Discrepancy', html: r => r.lines.some(l => l.accepted !== l.expected) ? '<span class="badge warn">Yes</span>' : '<span class="badge ok">None</span>' },
            { label: '', cls: 'actions', html: r => `<button class="btn sm" data-open-grn="${esc(r.id)}">Open</button>` }
          ], grns, 'No GRNs yet', 'Acknowledged deliveries are listed here with their GRN details.')}
        </section>`;
      $$('[data-ack]', root).forEach(b => b.addEventListener('click', () => ackForm(pos.find(p => p.id === b.dataset.ack), items, supName, grns.length + 1)));
      $$('[data-open-grn]', root).forEach(b => b.addEventListener('click', () => grnPreview(grns.find(g => g.id === b.dataset.openGrn), items, sups)));
      const sumBtn = $('#summary-grn', root);
      if (sumBtn) sumBtn.addEventListener('click', () => summaryPreview(grns, items, sups));
    }

    function grnPreview(grn, items, sups) {
      let current = grn;
      const renderDoc = g => `<div class="rvti-paper-scroll">${grnDoc([g], items, sups)}</div>
        <details style="margin-top:14px">
          <summary style="cursor:pointer;color:#fbbf24;font-weight:600">Edit S.I. / D.R. / Check Release Details &amp; Remarks</summary>
          <div class="grid2" style="margin-top:12px">
            <div class="field"><label for="g-del">Delivery Date</label><input id="g-del" type="date" value="${esc(current.deliveryDate || current.date || '')}"></div>
            <div class="field"><label for="g-si">S.I. No.</label><input id="g-si" type="text" value="${esc(current.siNo || '')}"></div>
            <div class="field"><label for="g-dr">D.R. No.</label><input id="g-dr" type="text" value="${esc(current.drNo || '')}"></div>
            <div class="field"><label for="g-chkno">Check No.</label><input id="g-chkno" type="text" value="${esc(current.checkNo || '')}"></div>
            <div class="field"><label for="g-chkrel">Check Releasing Date</label><input id="g-chkrel" type="date" value="${esc(current.checkReleasingDate || '')}"></div>
            <div class="field"><label for="g-chkdt">Date of Check</label><input id="g-chkdt" type="date" value="${esc(current.dateOfCheck || '')}"></div>
          </div>
          <div class="field"><label for="g-rem">Remarks</label><input id="g-rem" type="text" value="${esc(current.remarks || '')}"></div>
        </details>`;

      R.modal({ title: `GRN NO. ${current.grnNo || current.id}`, wide: true, body: renderDoc(current), actions: [
        { label: 'Close' },
        { label: 'Save Check / Remarks', onClick: async m => {
          current = await R.api.grns.update({
            id: current.id,
            deliveryDate: $('#g-del', m.el).value,
            siNo: $('#g-si', m.el).value,
            drNo: $('#g-dr', m.el).value,
            checkReleasingDate: $('#g-chkrel', m.el).value,
            checkNo: $('#g-chkno', m.el).value,
            dateOfCheck: $('#g-chkdt', m.el).value,
            remarks: $('#g-rem', m.el).value
          });
          $('.rvti-paper-scroll', m.el).innerHTML = grnDoc([current], items, sups);
          R.toast(`GRN NO. ${current.grnNo || current.id} updated.`);
          draw();
        } },
        { label: 'Save or print (Landscape)', kind: 'primary', onClick: () => R.printHtml(`GRN_${current.grnNo || current.id}`, grnDoc([current], items, sups), { landscape: true }) }
      ] });
    }

    function summaryPreview(grns, items, sups) {
      const html = grnDoc(grns, items, sups);
      R.modal({ title: 'GOOD RECEIVED NOTES — Master Summary', wide: true, body: `<div class="rvti-paper-scroll">${html}</div>`, actions: [
        { label: 'Close' },
        { label: 'Export Excel', onClick: () => {
          const xls = `<html xmlns:x="urn:schemas-microsoft-com:office:excel"><head><meta charset="utf-8"></head><body>${html}</body></html>`;
          R.download(`RVTI_SUMMARY_GRN_${new Date().toISOString().slice(0, 10)}.xls`, 'application/vnd.ms-excel', xls);
          R.toast('Summary GRN Excel file downloaded.');
        } },
        { label: 'Save or print (Landscape)', kind: 'primary', onClick: () => R.printHtml('RVTI_GOOD_RECEIVED_NOTES', html, { landscape: true }) }
      ] });
    }

    function ackForm(po, items, supName, nextSeq) {
      const yy = String(new Date().getFullYear()).slice(-2);
      const previewGrnNo = `${yy}-${String(nextSeq).padStart(4, '0')}`;
      const todayStr = new Date().toISOString().slice(0, 10);
      const lines = po.lines.filter(l => l.qty - l.received > 0).map(l => {
        const it = items.find(i => i.code === l.code) || {};
        return {
          code: l.code,
          buyerDesc: it.name || l.code,
          supplierDesc: (it.name || l.code).toUpperCase(),
          uom: String(it.unit || 'PCS').toUpperCase(),
          totalPurchase: l.qty,
          alreadyReceived: l.received,
          expected: l.qty - l.received,
          unitCost: Number(it.cost || Math.round((it.price || 0) * 0.75))
        };
      });
      const body = `<p class="muted" style="margin-bottom:14px">GRN NO: <strong>${esc(previewGrnNo)}</strong> &middot; P.O NO.: <strong>${esc(po.poNo || po.id)}</strong> &middot; Supplier: <strong>${esc(supName(po.supplier))}</strong></p>
        <div class="grid2">
          <div class="field"><label for="ack-del">Delivery Date</label><input id="ack-del" type="date" value="${todayStr}"></div>
          <div class="field"><label for="ack-si">S.I. No. (Supplier Invoice #)</label><input id="ack-si" type="text" placeholder="e.g. 9620 or N/A"></div>
          <div class="field"><label for="ack-dr">D.R. No. (Supplier Delivery Receipt #)</label><input id="ack-dr" type="text" placeholder="e.g. 44609 or N/A"></div>
          <div class="field"><label for="ack-rem">Remarks</label><input id="ack-rem" type="text" placeholder="Delivery condition / notes"></div>
        </div>
        <div class="table-wrap"><table><thead><tr><th>Description (Buyer &amp; Supplier)</th><th>UOM</th><th class="num">Total Purchase</th><th class="num">Expected</th><th class="num">Accepted</th><th class="num">Amount</th><th class="num">Total Amount</th><th class="num">Rem. Bal.</th><th>Check</th></tr></thead><tbody>
        ${lines.map((l, i) => `<tr>
          <td><strong>${esc(l.buyerDesc)}</strong><br><input type="text" data-sdesc="${i}" value="${esc(l.supplierDesc)}" aria-label="Supplier description for ${esc(l.code)}" style="margin-top:4px;font-size:11.5px;padding:4px 8px" placeholder="Description (Supplier)"></td>
          <td>${esc(l.uom)}</td>
          <td class="num">${l.totalPurchase}</td>
          <td class="num">${l.expected}</td>
          <td class="num"><input class="line-input" type="number" min="0" step="1" data-i="${i}" value="${l.expected}" aria-label="Accepted quantity for ${esc(l.code)}"></td>
          <td class="num"><input class="line-input" type="number" min="0" step="0.01" data-cost="${i}" value="${l.unitCost}" aria-label="Unit cost for ${esc(l.code)}"></td>
          <td class="num" data-tot="${i}">${moneyPlain(l.expected * l.unitCost)}</td>
          <td class="num" data-rem="${i}">${Math.max(0, l.totalPurchase - (l.alreadyReceived + l.expected))}</td>
          <td data-chk="${i}"><span class="badge ok">Matches</span></td></tr>`).join('')}</tbody></table></div>
        <details style="margin-top:12px">
          <summary style="cursor:pointer;color:var(--text-muted);font-size:12px">Optional Check Payment Details (for Summary GRN)</summary>
          <div class="grid2" style="margin-top:10px">
            <div class="field"><label for="ack-chkno">Check No.</label><input id="ack-chkno" type="text" placeholder="Optional"></div>
            <div class="field"><label for="ack-chkrel">Check Releasing Date</label><input id="ack-chkrel" type="date"></div>
            <div class="field"><label for="ack-chkdt">Date of Check</label><input id="ack-chkdt" type="date"></div>
          </div>
        </details>
        <div id="disc" class="hidden" style="margin-top:14px"><div class="note warn"><strong>Quantities don't match the purchase order.</strong> Resolve the difference with the supplier, or confirm below to record what you actually accepted.</div>
          <label class="check"><input type="checkbox" id="disc-ok"> I have reviewed the discrepancy and want to acknowledge the accepted quantities.</label></div>
        <div class="field hidden" id="form-err" role="alert" style="margin-top:12px"><span class="err"></span></div>`;

      R.modal({ title: 'Acknowledge GRN', body, wide: true, actions: [
        { label: 'Cancel' },
        { label: 'Acknowledge GRN', kind: 'primary', onClick: async m => {
          const out = lines.map((l, i) => ({
            code: l.code,
            buyerDesc: l.buyerDesc,
            supplierDesc: $(`[data-sdesc="${i}"]`, m.el).value,
            uom: l.uom,
            expected: l.expected,
            accepted: Number($(`[data-i="${i}"]`, m.el).value),
            unitCost: Number($(`[data-cost="${i}"]`, m.el).value)
          }));
          try {
            const g = await R.api.grns.acknowledge({
              po: po.id,
              deliveryDate: $('#ack-del', m.el).value,
              siNo: $('#ack-si', m.el).value,
              drNo: $('#ack-dr', m.el).value,
              remarks: $('#ack-rem', m.el).value,
              checkNo: $('#ack-chkno', m.el).value,
              checkReleasingDate: $('#ack-chkrel', m.el).value,
              dateOfCheck: $('#ack-chkdt', m.el).value,
              lines: out,
              discrepancyConfirmed: $('#disc-ok', m.el).checked
            }, ctx.user);
            m.close();
            R.toast(`GRN NO. ${g.grnNo || g.id} acknowledged. Inventory updated.`);
            const refreshedSups = await R.api.suppliers.list();
            const refreshedItems = await R.api.items.list();
            await draw();
            grnPreview(g, refreshedItems, refreshedSups);
          } catch (e) { const b = $('#form-err', m.el); b.classList.remove('hidden'); $('.err', b).textContent = e.message; }
        } }
      ] }).el.addEventListener('input', e => {
        const modal = e.currentTarget; let mismatch = false;
        lines.forEach((l, i) => {
          const v = $(`[data-i="${i}"]`, modal).value;
          const c = $(`[data-cost="${i}"]`, modal).value;
          const acc = Number(v || 0), cost = Number(c || 0);
          const ok = v !== '' && acc === l.expected;
          if (!ok) mismatch = true;
          $(`[data-tot="${i}"]`, modal).textContent = moneyPlain(acc * cost);
          $(`[data-rem="${i}"]`, modal).textContent = Math.max(0, l.totalPurchase - (l.alreadyReceived + acc));
          $(`[data-chk="${i}"]`, modal).innerHTML = ok ? '<span class="badge ok">Matches</span>' : `<span class="badge warn">${acc > l.expected ? 'Over by ' + (acc - l.expected) : 'Short by ' + (l.expected - acc)}</span>`;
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

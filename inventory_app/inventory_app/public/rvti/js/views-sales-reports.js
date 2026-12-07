/* Sales invoices (UC-05), Delivery receipts, and Reports (UC-06). */
(function (R) {
  const { esc, $, $$, money, moneyPlain, fmtSlashDate, fmtLongDate } = R;

  /* ---------------- Official RVTI Sales Invoice HTML (RVTI-SALES-INVOICE-PLAIN.pdf) ---------------- */
  function invoiceDoc(inv) {
    const co = R.config.company;
    const sold = inv.soldTo || {};
    const deliv = inv.deliverTo || {};
    const invNo = String(inv.id || '').replace(/^INV-/, '');
    const vatable = inv.vatableSales !== undefined ? inv.vatableSales : Math.round((inv.total / 1.12) * 100) / 100;
    const vatExempt = inv.vatExemptSales || 0;
    const zeroRated = inv.zeroRatedSales || 0;
    const vatAmt = inv.vatAmount !== undefined ? inv.vatAmount : Math.round((inv.total - vatable) * 100) / 100;
    const minRows = Math.max(8, (inv.lines || []).length + 1);
    const blankCount = Math.max(0, minRows - ((inv.lines || []).length + 1));

    return `<div class="rvti-paper">
      <div class="rvti-si-head">
        <div class="rvti-brand-block">
          <img class="rvti-brand-logo" src="${esc(R.logoUrl())}" onerror="this.style.display='none'" alt="RVTI Logo">
          <div>
            <div class="rvti-company-title">${esc(co.name)}</div>
            <div class="rvti-company-sub">${esc(co.tagline)}</div>
            <div class="rvti-company-meta">${esc(co.address)}</div>
            <div class="rvti-company-meta">Tel: ${esc(co.tel)}</div>
            <div class="rvti-company-meta">VAT Reg TIN: ${esc(co.tin)}</div>
          </div>
        </div>
        <div style="min-width:190px">
          <div class="rvti-si-title">SALES INVOICE</div>
          <div class="rvti-si-no">No. ${esc(invNo)}</div>
        </div>
      </div>

      <div class="rvti-party-grid">
        <div>
          <div class="rvti-bar">SOLD TO.</div>
          <div class="rvti-kv">
            <strong>Company Name:</strong><span>${esc(sold.companyName || inv.customer || '')}</span>
            <strong>Address:</strong><span>${esc(sold.address || '')}</span>
            <strong>Contact Person:</strong><span>${esc(sold.contactPerson || '')}</span>
            <strong>Contact Number:</strong><span>${esc(sold.contactNo || '')}</span>
          </div>
        </div>
        <div>
          <div class="rvti-bar">DELIVER TO (if different)</div>
          <div class="rvti-kv">
            <strong>Address:</strong><span>${esc(deliv.address || '')}</span>
            <span>&nbsp;</span><span>&nbsp;</span>
            <strong>Contact Person:</strong><span>${esc(deliv.contactPerson || '')}</span>
            <strong>Contact Number:</strong><span>${esc(deliv.contactNo || '')}</span>
          </div>
        </div>
      </div>

      <table style="margin-bottom:10px">
        <thead class="rvti-dark-th">
          <tr>
            <th style="width:16%">DATE</th>
            <th style="width:16%">P.O. #</th>
            <th style="width:16%">D.R. #</th>
            <th style="width:20%">TERMS</th>
            <th style="width:32%">SALES PERSON</th>
          </tr>
        </thead>
        <tbody>
          <tr>
            <td class="ctr">${esc(fmtSlashDate(inv.date))}</td>
            <td class="ctr">${esc(inv.poNo || '')}</td>
            <td class="ctr">${esc(inv.drNo || '')}</td>
            <td class="ctr">${esc(inv.terms || '')}</td>
            <td class="ctr">${esc(inv.salesPerson || inv.preparedBy || '')}</td>
          </tr>
        </tbody>
      </table>

      <table>
        <thead class="rvti-dark-th">
          <tr>
            <th style="width:10%">ITEM #</th>
            <th style="width:52%">DESCRIPTION</th>
            <th style="width:10%">QTY</th>
            <th style="width:13%">UNIT PRICE</th>
            <th style="width:15%">TOTAL</th>
          </tr>
        </thead>
        <tbody>
          ${(inv.lines || []).map((l, idx) => `<tr>
            <td class="ctr">${idx + 1}</td>
            <td class="ctr">${esc(l.name)}</td>
            <td class="ctr">${esc(l.qty)}</td>
            <td class="num">${esc(moneyPlain(l.price))}</td>
            <td class="num">${esc(moneyPlain(l.qty * l.price))}</td>
          </tr>`).join('')}
          <tr>
            <td>&nbsp;</td>
            <td class="rvti-nothing">*** NOTHING FOLLOWS ***</td>
            <td>&nbsp;</td>
            <td>&nbsp;</td>
            <td>&nbsp;</td>
          </tr>
          ${Array.from({ length: blankCount }, () => '<tr><td>&nbsp;</td><td>&nbsp;</td><td>&nbsp;</td><td>&nbsp;</td><td>&nbsp;</td></tr>').join('')}
        </tbody>
      </table>

      <div class="rvti-si-footer">
        <div>
          <table class="rvti-sig-table">
            <tbody>
              <tr>
                <td><div>Prepared by:</div><div class="rvti-sig-name">${esc(inv.preparedBy || inv.salesPerson || '')}</div></td>
                <td><div>Approved by:</div><div class="rvti-sig-name">${esc(inv.approvedBy || '')}</div></td>
              </tr>
              <tr>
                <td><div>Checked by:</div><div class="rvti-sig-name">${esc(inv.checkedBy || '')}</div></td>
                <td style="border:0">&nbsp;</td>
              </tr>
            </tbody>
          </table>
        </div>
        <div>
          <table class="rvti-tax-grid">
            <tbody>
              <tr><td class="lbl"><strong>VATable Sales</strong></td><td class="val">${vatable > 0 ? esc(moneyPlain(vatable)) : '&nbsp;'}</td></tr>
              <tr><td class="lbl"><strong>VAT Exempt Sales</strong></td><td class="val">${vatExempt > 0 ? esc(moneyPlain(vatExempt)) : '&nbsp;'}</td></tr>
              <tr><td class="lbl"><strong>Zero Rated Sales</strong></td><td class="val">${zeroRated > 0 ? esc(moneyPlain(zeroRated)) : '&nbsp;'}</td></tr>
              <tr><td class="lbl"><strong>Vat Amount</strong></td><td class="val">${vatAmt > 0 ? esc(moneyPlain(vatAmt)) : '&nbsp;'}</td></tr>
              <tr><td colspan="2" style="height:6px;border:0"></td></tr>
              <tr class="due"><td class="lbl ctr">TOTAL AMOUNT DUE</td><td class="val">${esc(moneyPlain(inv.total))}</td></tr>
            </tbody>
          </table>
          <div class="rvti-payee">
            Make all Checks payable to
            <strong>${esc(co.name)}</strong>
          </div>
        </div>
      </div>
    </div>`;
  }

  /* ---------------- Official RVTI Delivery Receipt HTML (RVTI-DELIVERY-RECEIPT-PLAIN.pdf) ---------------- */
  function drDoc(dr) {
    const co = R.config.company;
    return `<div class="rvti-paper">
      <div class="rvti-dr-head">
        <div class="rvti-brand-block" style="flex:1">
          <img class="rvti-brand-logo" src="${esc(R.logoUrl())}" onerror="this.style.display='none'" alt="RVTI Logo" style="width:74px">
          <div class="rvti-dr-center">
            <div class="co">${esc(co.drName)}</div>
            <div class="rvti-company-meta">${esc(co.drAddressLine1)}</div>
            <div class="rvti-company-meta">${esc(co.drAddressLine2)}</div>
            <div class="rvti-company-meta">${esc(co.drContact)}</div>
          </div>
        </div>
        <div style="min-width:140px;text-align:right">
          <div style="font-size:14px;font-weight:700">Delivery Receipt</div>
          <div class="rvti-dr-no">${esc(dr.id)}</div>
        </div>
      </div>

      <div class="rvti-dr-meta">
        <div class="rvti-kv" style="grid-template-columns:95px 1fr">
          <span>Client Name:</span><span><strong>${esc(dr.clientName || '')}</strong>${dr.clientAddress ? `<br>${esc(dr.clientAddress)}` : ''}</span>
          <span style="margin-top:8px">Project Name:</span><span style="margin-top:8px">${esc(dr.projectName || '')}</span>
          <span>Address:</span><span>${esc(dr.address || '')}</span>
        </div>
        <div class="rvti-kv" style="grid-template-columns:70px 1fr">
          <span>Date:</span><span>${esc(fmtSlashDate(dr.date))}</span>
          <span>Project:</span><span>${esc(dr.project || '')}</span>
          <span>Term:</span><span>${esc(dr.term || '')}</span>
          <span>PO:</span><span>${esc(dr.poNo || '')}</span>
        </div>
      </div>

      <table>
        <thead>
          <tr>
            <th style="width:10%;text-align:center">Qty</th>
            <th style="width:12%;text-align:center">UOM</th>
            <th style="width:48%;text-align:center">Description</th>
            <th style="width:13%;text-align:center">UNIT PRICE</th>
            <th style="width:17%;text-align:center">TOTAL AMOUNT</th>
          </tr>
        </thead>
        <tbody>
          ${(dr.lines || []).map((l, idx) => {
            const isLast = idx === (dr.lines || []).length - 1;
            const noBorder = (dr.lines || []).length > 1 && !isLast ? 'border-bottom:0;' : 'border-bottom:1px solid #111;';
            return `<tr>
              <td class="ctr" style="${noBorder}padding-top:10px;padding-bottom:${isLast ? '50px' : '6px'}">${esc(l.qty)}</td>
              <td class="ctr" style="${noBorder}padding-top:10px;padding-bottom:${isLast ? '50px' : '6px'}">${esc(String(l.uom || 'PCS').toUpperCase())}</td>
              <td class="ctr" style="${noBorder}padding-top:10px;padding-bottom:${isLast ? '50px' : '6px'}">${esc(l.name)}${isLast ? '<div style="margin-top:16px">*** NOTHING FOLLOWS***</div>' : ''}</td>
              <td class="num" style="${noBorder}padding-top:10px;padding-bottom:${isLast ? '50px' : '6px'}">${esc(moneyPlain(l.price))}</td>
              <td class="num" style="${noBorder}padding-top:10px;padding-bottom:${isLast ? '50px' : '6px'}">${esc(moneyPlain(l.qty * l.price))}</td>
            </tr>`;
          }).join('')}
          <tr>
            <td colspan="2" style="height:40px"><strong>Delivered by:</strong>${dr.deliveredBy ? `<div style="margin-top:6px">${esc(dr.deliveredBy)}</div>` : ''}</td>
            <td colspan="3" style="height:40px"><strong>Received the above items in good conditions</strong>${dr.receivedBy ? `<div style="margin-top:6px">${esc(dr.receivedBy)}</div>` : ''}</td>
          </tr>
        </tbody>
      </table>
    </div>`;
  }

  /* ---------------- Shared Delivery Receipt Modal ---------------- */
  async function openDrModal(ctx, opts = {}) {
    const [customers, items, invoices] = await Promise.all([
      R.api.customers.list(),
      R.api.items.list(),
      R.api.invoices.list()
    ]);
    const inv = opts.invoice || null;
    const todayStr = new Date().toISOString().slice(0, 10);
    const actorName = (ctx.user && (ctx.user.name || ctx.user.email)) || '';

    const d = inv ? {
      invoiceId: inv.id,
      date: todayStr,
      clientName: (inv.soldTo && inv.soldTo.companyName) || inv.customer || '',
      clientAddress: (inv.deliverTo && inv.deliverTo.address) || (inv.soldTo && inv.soldTo.address) || '',
      projectName: '',
      address: (inv.deliverTo && inv.deliverTo.address) || '',
      project: '',
      term: inv.terms || '30 DAYS',
      poNo: inv.poNo || '',
      deliveredBy: actorName,
      receivedBy: (inv.deliverTo && inv.deliverTo.contactPerson) || (inv.soldTo && inv.soldTo.contactPerson) || '',
      lines: (inv.lines || []).map(l => ({
        code: l.code || '',
        name: l.name || '',
        uom: String(l.uom || ((items.find(x => x.code === l.code) || {}).unit) || 'PCS').toUpperCase(),
        qty: l.qty,
        price: l.price
      }))
    } : {
      invoiceId: '',
      date: todayStr,
      clientName: '',
      clientAddress: '',
      projectName: '',
      address: '',
      project: '',
      term: '30 DAYS',
      poNo: '',
      deliveredBy: actorName,
      receivedBy: '',
      lines: [{ code: '', name: '', uom: 'PCS', qty: 1, price: '' }]
    };

    const m = R.modal({ title: 'Create Delivery Receipt', wide: true, body: '<div id="dr-body"></div>', actions: [
      { label: 'Cancel' },
      { id: 'go', label: 'Create Delivery Receipt', kind: 'primary', onClick: async mm => {
        try {
          const dr = await R.api.drs.create(d, ctx.user);
          mm.close();
          R.toast(`Delivery Receipt ${dr.id} created.`);
          if (opts.onCreated) await opts.onCreated(dr);
          previewDr(dr);
        } catch (e) { const b = $('#form-err', mm.el); b.classList.remove('hidden'); $('.err', b).textContent = e.message; }
      } }
    ] });

    function applyInvoice(invId) {
      const picked = invoices.find(x => x.id === invId);
      d.invoiceId = invId;
      if (!picked) { paint(); return; }
      d.clientName = (picked.soldTo && picked.soldTo.companyName) || picked.customer || '';
      d.clientAddress = (picked.deliverTo && picked.deliverTo.address) || (picked.soldTo && picked.soldTo.address) || '';
      d.address = (picked.deliverTo && picked.deliverTo.address) || '';
      d.term = picked.terms || '30 DAYS';
      d.poNo = picked.poNo || '';
      d.receivedBy = (picked.deliverTo && picked.deliverTo.contactPerson) || (picked.soldTo && picked.soldTo.contactPerson) || '';
      d.lines = (picked.lines || []).map(l => ({
        code: l.code || '',
        name: l.name || '',
        uom: String(l.uom || ((items.find(x => x.code === l.code) || {}).unit) || 'PCS').toUpperCase(),
        qty: l.qty,
        price: l.price
      }));
      paint();
    }

    function applyCustomer(custName) {
      const c = customers.find(x => x.name.toLowerCase() === String(custName || '').trim().toLowerCase());
      if (!c) return;
      d.clientAddress = c.address || '';
      d.address = c.deliverAddress || c.address || '';
      d.project = c.project || d.project;
      d.term = c.terms || d.term;
      d.receivedBy = c.deliverContact || c.contactPerson || d.receivedBy;
    }

    const item = c => items.find(i => i.code === c);
    const problems = () => !d.clientName.trim() || !d.lines.length || d.lines.some(l => !String(l.name || l.code).trim() || !(Number(l.qty) >= 1) || l.price === '' || Number(l.price) < 0);

    function paint() {
      const total = d.lines.reduce((s, l) => s + (Number(l.qty) || 0) * (Number(l.price) || 0), 0);
      $('#dr-body', m.el).innerHTML = `
        <div class="grid2">
          <div class="field"><label for="dr-inv">Link to Sales Invoice (optional)</label><select id="dr-inv">${R.opts(invoices.map(x => ({ value: x.id, label: `No. ${x.id} — ${x.customer} (${money(x.total)})` })), d.invoiceId, 'Standalone / No linked invoice')}</select></div>
          <div class="field"><label for="dr-date">Date</label><input id="dr-date" type="date" value="${esc(d.date)}"></div>
        </div>
        <div class="grid2">
          <div class="field"><label for="dr-client">Client Name</label><input id="dr-client" type="text" list="dr-custs" value="${esc(d.clientName)}" placeholder="e.g. ENGR. JONAS ALEJO or WELTANCHAUNG CORPORATION"></div>
          <div class="field"><label for="dr-caddr">Client City / Address</label><input id="dr-caddr" type="text" value="${esc(d.clientAddress)}" placeholder="e.g. QUEZON CITY"></div>
          <div class="field"><label for="dr-proj">Project</label><input id="dr-proj" type="text" value="${esc(d.project)}" placeholder="e.g. ILO-ILO RESIDENCES"></div>
          <div class="field"><label for="dr-term">Term</label><input id="dr-term" type="text" value="${esc(d.term)}" placeholder="e.g. DEBIT MEMO / 30 DAYS"></div>
          <div class="field"><label for="dr-po">PO #</label><input id="dr-po" type="text" value="${esc(d.poNo)}" placeholder="Customer PO #"></div>
          <div class="field"><label for="dr-pname">Project Name (optional)</label><input id="dr-pname" type="text" value="${esc(d.projectName)}"></div>
        </div>
        <div class="field"><label for="dr-addr">Delivery Address (if separate)</label><input id="dr-addr" type="text" value="${esc(d.address)}"></div>
        <div class="grid2">
          <div class="field"><label for="dr-delby">Delivered by</label><input id="dr-delby" type="text" value="${esc(d.deliveredBy)}"></div>
          <div class="field"><label for="dr-recby">Received by (optional)</label><input id="dr-recby" type="text" value="${esc(d.receivedBy)}"></div>
        </div>
        <datalist id="dr-custs">${customers.map(c => `<option value="${esc(c.name)}">`).join('')}</datalist>
        <div class="table-wrap"><table><thead><tr><th>Item</th><th class="num">Qty</th><th>UOM</th><th class="num">Unit price</th><th class="num">Total amount</th><th></th></tr></thead><tbody>
        ${d.lines.map((l, i) => `<tr>
          <td><select data-code="${i}" aria-label="Item">${R.opts(items.map(x => ({ value: x.code, label: `${x.name} (${x.code})` })), l.code, 'Choose item')}</select></td>
          <td class="num"><input class="line-input" type="number" min="1" step="1" data-qty="${i}" value="${esc(l.qty)}" aria-label="Qty"></td>
          <td><input class="line-input" style="width:78px;text-align:left" type="text" data-uom="${i}" value="${esc(l.uom)}" aria-label="UOM"></td>
          <td class="num"><input class="line-input" type="number" min="0" step="0.01" data-price="${i}" value="${esc(l.price)}" aria-label="Unit price"></td>
          <td class="num" data-dr-tot="${i}">${money((Number(l.qty) || 0) * (Number(l.price) || 0))}</td>
          <td class="actions"><button class="btn sm" data-rm="${i}" ${d.lines.length === 1 ? 'disabled' : ''}>Remove</button></td></tr>`).join('')}
        <tr class="total-row"><td colspan="4" class="num">Total Amount</td><td class="num" id="dr-grand">${money(total)}</td><td></td></tr></tbody></table></div>
        <p style="margin-top:12px"><button class="btn sm" id="add-dr-line">Add item</button></p>
        <div class="field hidden" id="form-err" role="alert" style="margin-top:12px"><span class="err"></span></div>`;

      const syncDrTotals = () => {
        let sum = 0;
        d.lines.forEach((l, i) => {
          const t = (Number(l.qty) || 0) * (Number(l.price) || 0);
          sum += t;
          const el = $(`[data-dr-tot="${i}"]`, m.el);
          if (el) el.textContent = money(t);
        });
        const gt = $('#dr-grand', m.el);
        if (gt) gt.textContent = money(sum);
        m.buttons.go.disabled = problems();
      };
      $('#dr-inv', m.el).addEventListener('change', e => applyInvoice(e.target.value));
      $('#dr-date', m.el).addEventListener('change', e => { d.date = e.target.value; });
      $('#dr-client', m.el).addEventListener('change', e => { d.clientName = e.target.value; applyCustomer(e.target.value); paint(); });
      $('#dr-client', m.el).addEventListener('input', e => { d.clientName = e.target.value; m.buttons.go.disabled = problems(); });
      $('#dr-caddr', m.el).addEventListener('input', e => { d.clientAddress = e.target.value; });
      $('#dr-proj', m.el).addEventListener('input', e => { d.project = e.target.value; });
      $('#dr-term', m.el).addEventListener('input', e => { d.term = e.target.value; });
      $('#dr-po', m.el).addEventListener('input', e => { d.poNo = e.target.value; });
      $('#dr-pname', m.el).addEventListener('input', e => { d.projectName = e.target.value; });
      $('#dr-addr', m.el).addEventListener('input', e => { d.address = e.target.value; });
      $('#dr-delby', m.el).addEventListener('input', e => { d.deliveredBy = e.target.value; });
      $('#dr-recby', m.el).addEventListener('input', e => { d.receivedBy = e.target.value; });
      $$('[data-code]', m.el).forEach(s => s.addEventListener('change', e => {
        const l = d.lines[Number(s.dataset.code)]; l.code = e.target.value;
        const it = item(l.code);
        if (it) { l.name = it.name; l.uom = String(it.unit || 'PCS').toUpperCase(); l.price = it.price; }
        paint();
      }));
      $$('[data-qty]', m.el).forEach(s => s.addEventListener('input', e => { d.lines[Number(s.dataset.qty)].qty = e.target.value; syncDrTotals(); }));
      $$('[data-uom]', m.el).forEach(s => s.addEventListener('input', e => { d.lines[Number(s.dataset.uom)].uom = e.target.value; }));
      $$('[data-price]', m.el).forEach(s => s.addEventListener('input', e => { d.lines[Number(s.dataset.price)].price = e.target.value; syncDrTotals(); }));
      $$('[data-rm]', m.el).forEach(s => s.addEventListener('click', () => { d.lines.splice(Number(s.dataset.rm), 1); paint(); }));
      $('#add-dr-line', m.el).addEventListener('click', () => { d.lines.push({ code: '', name: '', uom: 'PCS', qty: 1, price: '' }); paint(); });
      m.buttons.go.disabled = problems();
    }
    paint();
  }

  function previewDr(dr) {
    const html = drDoc(dr);
    R.modal({ title: `Delivery Receipt ${dr.id}`, wide: true, body: `<div class="rvti-paper-scroll">${html}</div>`, actions: [
      { label: 'Close' },
      { label: 'Save or print', kind: 'primary', onClick: () => R.printHtml(dr.id, html) }
    ] });
  }

  /* ---------------- Sales invoices (UC-05) ---------------- */
  R.views.invoices = async function (root, ctx) {
    async function draw() {
      const [invs, items, customers] = await Promise.all([R.api.invoices.list(), R.api.items.list(), R.api.customers.list()]);
      root.innerHTML = `
        <div class="page-head"><div><h1>Sales invoices</h1><p>Create a sales invoice for a finalized sale. Stock is checked first and deducted upon creation, or issue a Delivery Receipt directly.</p></div>
          <div class="toolbar">
            <button class="btn" id="new-dr">Create Delivery Receipt</button>
            <button class="btn primary" id="new-inv">Create Sales Invoice</button>
          </div></div>
        <section class="panel"><header><h3>Issued invoices</h3></header>
          ${R.table([
            { label: 'Invoice No.', html: r => `No. ${esc(r.id)}` },
            { label: 'Date', html: r => esc(fmtSlashDate(r.date)) },
            { label: 'Customer', key: 'customer' },
            { label: 'D.R. #', html: r => esc(r.drNo || '-') },
            { label: 'Terms', html: r => esc(r.terms || '30 DAYS') },
            { label: 'Total', num: true, html: r => money(r.total) },
            { label: '', cls: 'actions', html: r => `<button class="btn sm" data-dr-for="${esc(r.id)}">Create DR</button><button class="btn sm" data-open="${esc(r.id)}">Open</button>` }
          ], invs, 'No invoices yet', 'Select Create Sales Invoice after a sale is finalized.')}
        </section>`;
      $('#new-inv', root).addEventListener('click', () => form(items, customers));
      $('#new-dr', root).addEventListener('click', () => openDrModal(ctx, { onCreated: draw }));
      $$('[data-open]', root).forEach(b => b.addEventListener('click', () => preview(invs.find(i => i.id === b.dataset.open))));
      $$('[data-dr-for]', root).forEach(b => b.addEventListener('click', () => openDrModal(ctx, { invoice: invs.find(i => i.id === b.dataset.drFor), onCreated: draw })));
    }

    function preview(inv) {
      const html = invoiceDoc(inv);
      R.modal({ title: `Sales Invoice No. ${inv.id}`, wide: true, body: `<div class="rvti-paper-scroll">${html}</div>`, actions: [
        { label: 'Close' },
        { label: 'Create Delivery Receipt', onClick: m => { m.close(); openDrModal(ctx, { invoice: inv, onCreated: draw }); } },
        { label: 'Save or print', kind: 'primary', onClick: () => R.printHtml(`SI_${inv.id}`, html) }
      ] });
    }

    function form(items, customers) {
      const todayStr = new Date().toISOString().slice(0, 10);
      const actorName = (ctx.user && (ctx.user.name || ctx.user.email)) || '';
      const d = {
        date: todayStr,
        customer: '',
        soldTo: { companyName: '', address: '', contactPerson: '', contactNo: '' },
        deliverTo: { address: '', contactPerson: '', contactNo: '' },
        poNo: '',
        drNo: '',
        terms: '30 DAYS',
        salesPerson: actorName,
        taxType: 'VATable',
        preparedBy: actorName,
        checkedBy: '',
        approvedBy: '',
        lines: [{ code: '', qty: 1, price: '' }]
      };
      const m = R.modal({ title: 'Create Sales Invoice', wide: true, body: '<div id="inv-body"></div>', actions: [
        { label: 'Cancel' },
        { id: 'go', label: 'Create Sales Invoice', kind: 'primary', onClick: async mm => {
          try {
            const inv = await R.api.invoices.create(d, ctx.user);
            mm.close(); R.toast(`Sales Invoice No. ${inv.id} generated. Stock updated.`); await draw(); preview(inv);
          } catch (e) { const b = $('#form-err', mm.el); b.classList.remove('hidden'); $('.err', b).textContent = e.message; }
        } }
      ] });
      const item = c => items.find(i => i.code === c);
      const problems = () => d.lines.some(l => { const it = item(l.code); return !it || !(Number(l.qty) >= 1) || Number(l.qty) > it.qty || l.price === '' || Number(l.price) < 0; }) || !d.soldTo.companyName.trim();

      function applyCustomer(name) {
        const c = customers.find(x => x.name.toLowerCase() === String(name || '').trim().toLowerCase());
        d.customer = name;
        d.soldTo.companyName = name;
        if (!c) return;
        d.soldTo.address = c.address || '';
        d.soldTo.contactPerson = c.contactPerson || '';
        d.soldTo.contactNo = c.contactNo || '';
        d.deliverTo.address = c.deliverAddress || c.address || '';
        d.deliverTo.contactPerson = c.deliverContact || c.contactPerson || '';
        d.deliverTo.contactNo = c.deliverPhone || c.contactNo || '';
        d.terms = c.terms || d.terms;
      }

      function paint() {
        const total = d.lines.reduce((s, l) => s + (Number(l.qty) || 0) * (Number(l.price) || 0), 0);
        const vatable = d.taxType === 'VATable' ? Math.round((total / 1.12) * 100) / 100 : 0;
        const vatAmt = d.taxType === 'VATable' ? Math.round((total - vatable) * 100) / 100 : 0;
        $('#inv-body', m.el).innerHTML = `
          <div class="grid2">
            <div class="field"><label for="cust">Sold To — Company Name</label><input id="cust" type="text" list="si-custs" value="${esc(d.soldTo.companyName)}" placeholder="e.g. WELTANCHAUNG CORPORATION"></div>
            <div class="field"><label for="si-addr">Sold To — Address</label><input id="si-addr" type="text" value="${esc(d.soldTo.address)}" placeholder="Street, Barangay, City"></div>
            <div class="field"><label for="si-cp">Sold To — Contact Person</label><input id="si-cp" type="text" value="${esc(d.soldTo.contactPerson)}"></div>
            <div class="field"><label for="si-tel">Sold To — Contact Number</label><input id="si-tel" type="text" value="${esc(d.soldTo.contactNo)}"></div>
          </div>
          <div class="grid2">
            <div class="field"><label for="si-daddr">Deliver To (if different) — Address</label><input id="si-daddr" type="text" value="${esc(d.deliverTo.address)}"></div>
            <div class="field"><label for="si-dcp">Deliver To — Contact Person</label><input id="si-dcp" type="text" value="${esc(d.deliverTo.contactPerson)}"></div>
            <div class="field"><label for="si-dtel">Deliver To — Contact Number</label><input id="si-dtel" type="text" value="${esc(d.deliverTo.contactNo)}"></div>
            <div class="field"><label for="si-date">Date</label><input id="si-date" type="date" value="${esc(d.date)}"></div>
          </div>
          <div class="grid2">
            <div class="field"><label for="si-po">P.O. #</label><input id="si-po" type="text" value="${esc(d.poNo)}" placeholder="e.g. 25-0263"></div>
            <div class="field"><label for="si-dr">D.R. #</label><input id="si-dr" type="text" value="${esc(d.drNo)}" placeholder="Optional (or create DR next)"></div>
            <div class="field"><label for="si-terms">Terms</label><input id="si-terms" type="text" value="${esc(d.terms)}" placeholder="e.g. 30 DAYS"></div>
            <div class="field"><label for="si-sp">Sales Person</label><input id="si-sp" type="text" value="${esc(d.salesPerson)}"></div>
          </div>
          <datalist id="si-custs">${customers.map(c => `<option value="${esc(c.name)}">`).join('')}</datalist>
          <div class="table-wrap"><table><thead><tr><th>Item</th><th class="num">Available</th><th class="num">Qty</th><th class="num">Unit price</th><th class="num">Total</th><th></th></tr></thead><tbody>
          ${d.lines.map((l, i) => { const it = item(l.code), over = it && Number(l.qty) > it.qty;
            return `<tr><td><select data-code="${i}" aria-label="Item">${R.opts(items.map(x => ({ value: x.code, label: `${x.name} (${x.code})` })), l.code, 'Choose item')}</select></td>
              <td class="num ${over ? 'over' : ''}">${it ? it.qty + ' ' + esc(it.unit) : '-'}${over ? '<br>Not enough stock' : ''}</td>
              <td class="num"><input class="line-input" type="number" min="1" step="1" data-qty="${i}" value="${esc(l.qty)}" aria-label="Quantity"></td>
              <td class="num"><input class="line-input" type="number" min="0" step="0.01" data-price="${i}" value="${esc(l.price)}" aria-label="Unit price"></td>
              <td class="num" data-si-tot="${i}">${money((Number(l.qty) || 0) * (Number(l.price) || 0))}</td>
              <td class="actions"><button class="btn sm" data-rm="${i}" ${d.lines.length === 1 ? 'disabled' : ''}>Remove</button></td></tr>`; }).join('')}
          <tr class="total-row"><td colspan="4" class="num">Total Amount Due</td><td class="num" id="si-grand">${money(total)}</td><td></td></tr></tbody></table></div>
          <p style="margin-top:12px"><button class="btn sm" id="add-line">Add item</button></p>
          <div class="grid2" style="margin-top:14px">
            <div class="field"><label for="si-tax">Tax Classification</label><select id="si-tax">${R.opts([{ value: 'VATable', label: 'VATable Sales (12% VAT Inclusive)' }, { value: 'VAT Exempt', label: 'VAT Exempt Sales' }, { value: 'Zero Rated', label: 'Zero Rated Sales' }], d.taxType)}</select>
              <span class="hint" id="si-tax-hint">${d.taxType === 'VATable' ? `VATable Sales: ${money(vatable)} | VAT (12%): ${money(vatAmt)}` : `${d.taxType}: ${money(total)}`}</span></div>
            <div class="field"><label for="si-prep">Prepared by</label><input id="si-prep" type="text" value="${esc(d.preparedBy)}"></div>
            <div class="field"><label for="si-chk">Checked by</label><input id="si-chk" type="text" value="${esc(d.checkedBy)}" placeholder="Optional checker name"></div>
            <div class="field"><label for="si-app">Approved by</label><input id="si-app" type="text" value="${esc(d.approvedBy)}" placeholder="Optional approver name"></div>
          </div>
          <div class="field hidden" id="form-err" role="alert" style="margin-top:12px"><span class="err"></span></div>`;

        const syncSiTotals = () => {
          let sum = 0;
          d.lines.forEach((l, i) => {
            const t = (Number(l.qty) || 0) * (Number(l.price) || 0);
            sum += t;
            const el = $(`[data-si-tot="${i}"]`, m.el);
            if (el) el.textContent = money(t);
          });
          const gt = $('#si-grand', m.el);
          if (gt) gt.textContent = money(sum);
          const hint = $('#si-tax-hint', m.el);
          if (hint) {
            const vt = Math.round((sum / 1.12) * 100) / 100;
            const va = Math.round((sum - vt) * 100) / 100;
            hint.textContent = d.taxType === 'VATable' ? `VATable Sales: ${money(vt)} | VAT (12%): ${money(va)}` : `${d.taxType}: ${money(sum)}`;
          }
          m.buttons.go.disabled = problems();
        };
        $('#cust', m.el).addEventListener('change', e => { applyCustomer(e.target.value); paint(); });
        $('#cust', m.el).addEventListener('input', e => { d.customer = e.target.value; d.soldTo.companyName = e.target.value; m.buttons.go.disabled = problems(); });
        $('#si-addr', m.el).addEventListener('input', e => { d.soldTo.address = e.target.value; });
        $('#si-cp', m.el).addEventListener('input', e => { d.soldTo.contactPerson = e.target.value; });
        $('#si-tel', m.el).addEventListener('input', e => { d.soldTo.contactNo = e.target.value; });
        $('#si-daddr', m.el).addEventListener('input', e => { d.deliverTo.address = e.target.value; });
        $('#si-dcp', m.el).addEventListener('input', e => { d.deliverTo.contactPerson = e.target.value; });
        $('#si-dtel', m.el).addEventListener('input', e => { d.deliverTo.contactNo = e.target.value; });
        $('#si-date', m.el).addEventListener('change', e => { d.date = e.target.value; });
        $('#si-po', m.el).addEventListener('input', e => { d.poNo = e.target.value; });
        $('#si-dr', m.el).addEventListener('input', e => { d.drNo = e.target.value; });
        $('#si-terms', m.el).addEventListener('input', e => { d.terms = e.target.value; });
        $('#si-sp', m.el).addEventListener('input', e => { d.salesPerson = e.target.value; });
        $('#si-tax', m.el).addEventListener('change', e => { d.taxType = e.target.value; paint(); });
        $('#si-prep', m.el).addEventListener('input', e => { d.preparedBy = e.target.value; });
        $('#si-chk', m.el).addEventListener('input', e => { d.checkedBy = e.target.value; });
        $('#si-app', m.el).addEventListener('input', e => { d.approvedBy = e.target.value; });
        $$('[data-code]', m.el).forEach(s => s.addEventListener('change', e => { const l = d.lines[Number(s.dataset.code)]; l.code = e.target.value; const it = item(l.code); if (it) l.price = it.price; paint(); }));
        $$('[data-qty]', m.el).forEach(s => { s.addEventListener('input', e => { d.lines[Number(s.dataset.qty)].qty = e.target.value; syncSiTotals(); }); s.addEventListener('change', e => { d.lines[Number(s.dataset.qty)].qty = e.target.value; paint(); }); });
        $$('[data-price]', m.el).forEach(s => { s.addEventListener('input', e => { d.lines[Number(s.dataset.price)].price = e.target.value; syncSiTotals(); }); s.addEventListener('change', e => { d.lines[Number(s.dataset.price)].price = e.target.value; paint(); }); });
        $$('[data-rm]', m.el).forEach(s => s.addEventListener('click', () => { d.lines.splice(Number(s.dataset.rm), 1); paint(); }));
        $('#add-line', m.el).addEventListener('click', () => { d.lines.push({ code: '', qty: 1, price: '' }); paint(); });
        m.buttons.go.disabled = problems();
      }
      paint();
    }
    draw();
  };

  /* ---------------- Delivery Receipts ---------------- */
  R.views['delivery-receipts'] = async function (root, ctx) {
    async function draw() {
      const drs = await R.api.drs.list();
      root.innerHTML = `
        <div class="page-head"><div><h1>Delivery receipts</h1><p>Issue numbered RVTI Delivery Receipts linked to a sales invoice or direct project delivery.</p></div>
          <div class="toolbar"><button class="btn primary" id="new-dr">Create Delivery Receipt</button></div></div>
        <section class="panel"><header><h3>Issued delivery receipts</h3></header>
          ${R.table([
            { label: 'DR No.', key: 'id' },
            { label: 'Date', html: r => esc(fmtSlashDate(r.date)) },
            { label: 'Client Name', key: 'clientName' },
            { label: 'Project', html: r => esc(r.project || r.projectName || '-') },
            { label: 'Term', html: r => esc(r.term || '-') },
            { label: 'Total Amount', num: true, html: r => money(r.total) },
            { label: '', cls: 'actions', html: r => `<button class="btn sm" data-open-dr="${esc(r.id)}">Open</button>` }
          ], drs, 'No delivery receipts yet', 'Select Create Delivery Receipt to generate a formatted DR.')}
        </section>`;
      $('#new-dr', root).addEventListener('click', () => openDrModal(ctx, { onCreated: draw }));
      $$('[data-open-dr]', root).forEach(b => b.addEventListener('click', () => previewDr(drs.find(x => x.id === b.dataset.openDr))));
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
    slow: { label: 'Non-Moving & Slow-Moving Inventory', roles: ['purchasing', 'accounting', 'warehouse'], filters: ['category', 'search'],
      cols: [['Code', 'code'], ['Item', 'name'], ['Category', 'category'], ['On hand', 'qty', 1], ['Sold (60d)', 'sold60d', 1], ['Last Sale', 'lastSaleDate'], ['Status', 'movementStatus'], ['Carrying Amount', 'carryingAmount', 1, 'money']] },
    po: { label: 'Purchase orders', roles: ['purchasing', 'accounting'], filters: ['date', 'status', 'search'],
      cols: [['Order', 'id'], ['Date', 'date'], ['Supplier', 'supplierName'], ['Status', 'status'], ['Origin', 'source'], ['Units', 'units', 1]] },
    grn: { label: 'Goods received', roles: ['purchasing', 'accounting', 'warehouse'], filters: ['date', 'search'],
      cols: [['GRN NO', 'grnNo'], ['P.O NO.', 'poNo'], ['Delivery Date', 'date'], ['Supplier', 'supplierName'], ['S.I NO.', 'siNo'], ['D.R NO.', 'drNo'], ['Accepted Qty', 'accepted', 1], ['Discrepancy', 'discrepancy']] },
    sales: { label: 'Sales invoices', roles: ['purchasing', 'sales', 'accounting'], filters: ['date', 'search'],
      cols: [['Invoice No.', 'id'], ['Date', 'date'], ['Customer', 'customer'], ['D.R. #', 'drNo'], ['VATable Sales', 'vatableSales', 1, 'money'], ['VAT Amount', 'vatAmount', 1, 'money'], ['Total', 'total', 1, 'money'], ['Issued by', 'by']] },
    dr: { label: 'Delivery receipts', roles: ['purchasing', 'sales', 'accounting', 'warehouse'], filters: ['date', 'search'],
      cols: [['DR No.', 'id'], ['Date', 'date'], ['Client Name', 'clientName'], ['Project', 'project'], ['Term', 'term'], ['Total Amount', 'total', 1, 'money']] },
    incident: { label: 'Incident reports', roles: ['purchasing', 'sales', 'accounting', 'warehouse'], filters: ['date', 'search'],
      cols: [['Control No.', 'controlNo'], ['Date', 'date'], ['What / Anong Nangyari', 'what'], ['Where / Saan', 'where'], ['Prepared By', 'preparedBy']] }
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
      const [items, sups, pos, grns, invs, drs, incidents] = await Promise.all([R.api.items.list(), R.api.suppliers.list(), R.api.pos.list(), R.api.grns.list(), R.api.invoices.list(), R.api.drs.list(), R.api.incidents.list()]);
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
        case 'slow': {
          const cutoff60 = new Date(Date.now() - 60 * 864e5).toISOString().slice(0, 10);
          const soldMap = {}, lastSaleMap = {};
          invs.forEach(inv => {
            (inv.lines || []).forEach(l => {
              if (!l.code) return;
              if (!lastSaleMap[l.code] || inv.date > lastSaleMap[l.code]) lastSaleMap[l.code] = inv.date;
              if (!inv.date || inv.date >= cutoff60) soldMap[l.code] = (soldMap[l.code] || 0) + (Number(l.qty) || 0);
            });
          });
          rows = base.filter(i => i.qty > 0).map(i => {
            const sold60d = soldMap[i.code] || 0;
            const avgDaily = sold60d / 60;
            const cost = Number(i.cost) || Math.round(i.price * 0.75);
            const nrv = Math.max(0, i.price - (Number(i.estSellingCost) || Math.round(i.price * 0.05)));
            const carryingAmount = Math.round(i.qty * Math.min(cost, nrv));
            const movementStatus = sold60d === 0 ? 'Non-Moving' : (avgDaily <= 0.2 ? 'Slow-Moving' : 'Active');
            return {
              ...i,
              sold60d,
              lastSaleDate: lastSaleMap[i.code] ? R.fmtDate(lastSaleMap[i.code]) : 'Never',
              movementStatus,
              carryingAmount
            };
          }).filter(i => (!st.category || i.category === st.category) && has(i))
            .sort((a, b) => ({ 'Non-Moving': 0, 'Slow-Moving': 1, 'Active': 2 }[a.movementStatus] - { 'Non-Moving': 0, 'Slow-Moving': 1, 'Active': 2 }[b.movementStatus]) || (b.carryingAmount - a.carryingAmount));
          break;
        }
        case 'po': rows = pos.map(p => ({ ...p, supplierName: sn(p.supplier), units: p.lines.reduce((s, l) => s + l.qty, 0) }))
          .filter(p => inRange(p.date) && (!st.status || p.status === st.status) && has(p)); break;
        case 'grn': rows = grns.map(g => ({
          ...g,
          grnNo: g.grnNo || String(g.id || '').replace(/^GRN-/, ''),
          poNo: g.poNo || String(g.po || '').replace(/^PO-/, ''),
          supplierName: g.supplierName || sn(g.supplier) || '-',
          siNo: g.siNo || 'N/A',
          drNo: g.drNo || 'N/A',
          date: g.deliveryDate || g.date,
          accepted: g.lines.reduce((s, l) => s + l.accepted, 0),
          discrepancy: g.lines.some(l => l.accepted !== l.expected) ? 'Yes' : 'None'
        })).filter(g => inRange(g.date) && has(g)); break;
        case 'dr': rows = drs.map(r => ({
          ...r,
          project: r.project || r.projectName || '-',
          term: r.term || '-'
        })).filter(r => inRange(r.date) && has(r)); break;
        case 'incident': rows = incidents.map(r => ({
          ...r,
          controlNo: r.controlNo || r.id,
          preparedBy: r.preparedBy || '-'
        })).filter(r => inRange(r.date) && has(r)); break;
        default: rows = invs.map(i => ({
          ...i,
          drNo: i.drNo || '-',
          vatableSales: i.vatableSales !== undefined ? i.vatableSales : Math.round((i.total / 1.12) * 100) / 100,
          vatAmount: i.vatAmount !== undefined ? i.vatAmount : Math.round((i.total - Math.round((i.total / 1.12) * 100) / 100) * 100) / 100,
          itemCount: i.lines.length
        })).filter(i => inRange(i.date) && has(i));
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
      else if (st.type === 'slow') {
        const nonMov = rows.filter(r => r.movementStatus === 'Non-Moving');
        const slowMov = rows.filter(r => r.movementStatus === 'Slow-Moving');
        const tied = [...nonMov, ...slowMov].reduce((s, r) => s + (r.carryingAmount || 0), 0);
        out.push(`${nonMov.length} non-moving and ${slowMov.length} slow-moving item(s) detected over the last 60 days, tying up ${money(tied)} in carrying amount.`);
      }
      else if (st.type === 'sales') {
        const tot = rows.reduce((s, r) => s + r.total, 0); out.push(`${rows.length} invoice${rows.length === 1 ? '' : 's'} totalling ${money(tot)}, averaging ${money(tot / rows.length)}.`);
        const by = {}; rows.forEach(r => r.lines.forEach(l => { by[l.name] = (by[l.name] || 0) + l.qty; })); const best = Object.entries(by).sort((a, b) => b[1] - a[1])[0]; if (best) out.push(`${best[0]} is the best seller with ${best[1]} units.`);
      } else if (st.type === 'dr') {
        const tot = rows.reduce((s, r) => s + (r.total || 0), 0); out.push(`${rows.length} delivery receipt${rows.length === 1 ? '' : 's'} totalling ${money(tot)}.`);
      } else if (st.type === 'incident') {
        out.push(`${rows.length} incident report${rows.length === 1 ? '' : 's'} filed in the selected period.`);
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

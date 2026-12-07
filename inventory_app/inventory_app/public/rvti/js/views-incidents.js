/* Incident Report (Agarang Pag-Uulat ng Pangyayari) matching RVTI-INCIDENT-REPORT-SAMPLE-COPY.pdf. */
(function (R) {
  const { esc, $, $$, fmtSlashDate, logoUrl } = R;
  const CO = R.config.company || {};

  function ruledSection(label, text) {
    const clean = String(text || '').trim();
    return `
      <div class="rvti-ir-sec">
        <div class="rvti-ir-q">${esc(label)}</div>
        <div class="rvti-ir-lines">
          <div class="rvti-ir-text">${esc(clean)}</div>
        </div>
      </div>`;
  }

  function incidentDoc(r) {
    const addr1 = CO.irAddressLine1 || 'RM 102, WC Bldg. 192 A. Luna St., Brgy. Poblacion';
    const addr2 = CO.irAddressLine2 || 'Mandaluyong City';
    const tel = CO.irTel || '8532-3782';
    const email = CO.irEmail || 'info_rvti2017@yahoo.com';
    const coName = CO.name || 'REISE VERKAUFE TRADERS INCORPORATED';
    const dateVal = fmtSlashDate(r.date) || r.date || '';
    const ctrlNo = r.controlNo || r.id || '';

    return `<div class="rvti-paper rvti-ir">
      <div class="rvti-ir-head">
        <img src="${esc(logoUrl())}" alt="RVTI Logo" class="rvti-ir-logo" onerror="this.style.display='none'">
        <div class="rvti-ir-co">
          <div class="rvti-ir-co-name">${esc(coName)}</div>
          <div class="rvti-ir-co-meta">${esc(addr1)}</div>
          <div class="rvti-ir-co-meta">${esc(addr2)}</div>
          <div class="rvti-ir-co-meta">Tel no.: ${esc(tel)}</div>
          <div class="rvti-ir-co-meta">Email address: ${esc(email)}</div>
        </div>
      </div>

      <div class="rvti-ir-title-wrap">
        <div class="rvti-ir-title">INCIDENT REPORT FORM</div>
        <div class="rvti-ir-sub">(AGARANG PAG-UULAT NG PANGYAYARI)</div>
      </div>

      <div class="rvti-ir-meta">
        <div class="rvti-ir-meta-item">
          <span class="lbl">DATE/PETSA:</span>
          <span class="line">${esc(dateVal)}</span>
        </div>
        <div class="rvti-ir-meta-item">
          <span class="lbl">CONTROL NO.</span>
          <span class="line">${esc(ctrlNo)}</span>
        </div>
      </div>

      <div class="rvti-ir-body">
        ${ruledSection('A. WHAT/ANONG NANGYARI?', r.what)}
        ${ruledSection('B. WHO/SINO ANG KASANGKOT?', r.who)}
        ${ruledSection('C. WHEN (DATE & TIME) / KAILAN AT ANONG ORAS NANGYARI?', r.when)}
        ${ruledSection('D. WHERE / SAAN NANGYARI?', r.where)}
        ${ruledSection('E. WHY / BAKIT NANGYARI?', r.why)}
        ${ruledSection('F. HOW / PAANO NANGYARI?', r.how)}
      </div>

      <div class="rvti-ir-sigs">
        <div class="rvti-ir-sig-col">
          <div class="rvti-ir-sig-lbl">PREPARED BY:</div>
          <div class="rvti-ir-sig-space">${esc(r.preparedBy || '')}</div>
          <div class="rvti-ir-sig-cap">SIGNATURE OVER PRINTED NAME</div>
        </div>
        <div class="rvti-ir-sig-col">
          <div class="rvti-ir-sig-lbl">RECEIVED BY:</div>
          <div class="rvti-ir-sig-space">${esc(r.receivedBy || '')}</div>
          <div class="rvti-ir-sig-cap">SIGNATURE OVER PRINTED NAME</div>
        </div>
      </div>
    </div>`;
  }

  function previewIncident(r) {
    if (!r) return;
    R.modal({
      title: `Incident Report ${r.controlNo || r.id}`,
      wide: true,
      body: `<div class="rvti-paper-scroll">${incidentDoc(r)}</div>`,
      actions: [
        { label: 'Close' },
        { label: 'Save or print', kind: 'primary', onClick: () => R.printHtml(`Incident Report ${r.controlNo || r.id}`, incidentDoc(r)) }
      ]
    });
  }

  async function openIncidentModal(ctx, { onCreated, prefill = {} } = {}) {
    const items = await R.api.items.list();
    const todayStr = new Date().toISOString().slice(0, 10);
    const nowTime = new Date().toLocaleTimeString([], { hour: 'numeric', minute: '2-digit' });
    const d = {
      date: prefill.date || todayStr,
      controlNo: prefill.control_no || '',
      itemCode: prefill.item_code || '',
      qtyAffected: prefill.qty_affected || '',
      what: prefill.what || '',
      who: prefill.who || '',
      when: prefill.when || `${fmtSlashDate(todayStr)} at ${nowTime}`,
      where: prefill.where || 'RVTI Warehouse, Mandaluyong City',
      why: prefill.why || '',
      how: prefill.how || '',
      preparedBy: prefill.prepared_by || (ctx.user && (ctx.user.name || ctx.user.email)) || '',
      receivedBy: prefill.received_by || ''
    };

    const m = R.modal({
      title: 'Create Incident Report',
      wide: true,
      body: `<form id="ir-form" class="ir-form">
        <div class="grid2">
          <div class="field"><label for="ir-date">Date / Petsa</label><input id="ir-date" type="date" value="${esc(d.date)}" required></div>
          <div class="field"><label for="ir-ctrl">Control No. (optional)</label><input id="ir-ctrl" type="text" value="${esc(d.controlNo)}" placeholder="Auto-generated (e.g. IR-26-0002)"></div>
          <div class="field"><label for="ir-item">Related Item (optional)</label><select id="ir-item">${R.opts(items.map(i => ({ value: i.code, label: `${i.name} (${i.code})` })), d.itemCode, 'None / General incident')}</select></div>
          <div class="field"><label for="ir-qty">Qty Affected (optional)</label><input id="ir-qty" type="number" min="0" step="1" value="${esc(d.qtyAffected)}" placeholder="0"></div>
        </div>
        <div class="field"><label for="ir-what">A. WHAT / ANONG NANGYARI?</label><textarea id="ir-what" rows="2" placeholder="Describe what happened..." required>${esc(d.what)}</textarea></div>
        <div class="field"><label for="ir-who">B. WHO / SINO ANG KASANGKOT?</label><textarea id="ir-who" rows="2" placeholder="Names and roles of personnel or parties involved..." required>${esc(d.who)}</textarea></div>
        <div class="grid2">
          <div class="field"><label for="ir-when">C. WHEN (DATE &amp; TIME) / KAILAN AT ANONG ORAS NANGYARI?</label><input id="ir-when" type="text" value="${esc(d.when)}" required></div>
          <div class="field"><label for="ir-where">D. WHERE / SAAN NANGYARI?</label><input id="ir-where" type="text" value="${esc(d.where)}" required></div>
        </div>
        <div class="field"><label for="ir-why">E. WHY / BAKIT NANGYARI?</label><textarea id="ir-why" rows="2" placeholder="Root cause or reason..." required>${esc(d.why)}</textarea></div>
        <div class="field"><label for="ir-how">F. HOW / PAANO NANGYARI?</label><textarea id="ir-how" rows="2" placeholder="Sequence of events / immediate action taken..." required>${esc(d.how)}</textarea></div>
        <div class="grid2">
          <div class="field"><label for="ir-prep">Prepared By</label><input id="ir-prep" type="text" value="${esc(d.preparedBy)}" required></div>
          <div class="field"><label for="ir-recv">Received By</label><input id="ir-recv" type="text" value="${esc(d.receivedBy)}" placeholder="Supervisor / Head name (optional)"></div>
        </div>
        <div class="field hidden" id="ir-err" role="alert"><span class="err"></span></div>
      </form>`,
      actions: [
        { label: 'Cancel' },
        {
          id: 'go',
          label: 'Create Incident Report',
          kind: 'primary',
          onClick: async (modal, btn) => {
            const val = id => ($('#' + id, modal.el) ? $('#' + id, modal.el).value : '');
            const errEl = $('#ir-err', modal.el);
            errEl.classList.add('hidden');
            btn.disabled = true;
            try {
              const rec = await R.api.incidents.create({
                date: val('ir-date'),
                controlNo: val('ir-ctrl'),
                itemCode: val('ir-item'),
                qtyAffected: val('ir-qty'),
                what: val('ir-what'),
                who: val('ir-who'),
                when: val('ir-when'),
                where: val('ir-where'),
                why: val('ir-why'),
                how: val('ir-how'),
                preparedBy: val('ir-prep'),
                receivedBy: val('ir-recv')
              }, ctx.user);
              modal.close();
              R.toast(`Incident Report ${rec.controlNo} created.`);
              if (onCreated) await onCreated(rec);
              previewIncident(rec);
            } catch (e) {
              $('.err', errEl).textContent = e.message;
              errEl.classList.remove('hidden');
              btn.disabled = false;
            }
          }
        }
      ]
    });

    const syncBtn = () => {
      const req = ['ir-what', 'ir-who', 'ir-when', 'ir-where', 'ir-why', 'ir-how'];
      m.buttons.go.disabled = req.some(id => !($('#' + id, m.el)?.value || '').trim());
    };
    $$('input, textarea', m.el).forEach(el => el.addEventListener('input', syncBtn));
    syncBtn();
  }

  R.views.incidents = async function (root, ctx) {
    async function draw() {
      const incidents = await R.api.incidents.list();
      root.innerHTML = `
        <div class="page-head">
          <div>
            <h1>Incident reports</h1>
            <p>File and print official RVTI Incident Report Forms (Agarang Pag-Uulat ng Pangyayari).</p>
          </div>
          <div class="toolbar">
            <button class="btn" id="scan-ir">Scan &amp; Auto-Fill</button>
            <button class="btn primary" id="new-ir">Create Incident Report</button>
          </div>
        </div>
        <section class="panel">
          <header><h3>Filed incident reports</h3></header>
          ${R.table([
            { label: 'Control No.', html: r => esc(r.controlNo || r.id) },
            { label: 'Date / Petsa', html: r => esc(fmtSlashDate(r.date)) },
            { label: 'What / Anong Nangyari', html: r => esc(r.what.length > 75 ? r.what.slice(0, 75) + '...' : r.what) },
            { label: 'Where / Saan', key: 'where' },
            { label: 'Prepared By', key: 'preparedBy' },
            { label: '', cls: 'actions', html: r => `<button class="btn sm" data-open-ir="${esc(r.id)}">Open</button>` }
          ], incidents, 'No incident reports yet', 'Select Create Incident Report to file a new report.')}
        </section>`;
      $('#scan-ir', root).addEventListener('click', () => R.openScanModal('incident_report', draft => openIncidentModal(ctx, { onCreated: draw, prefill: draft.fields || {} })));
      $('#new-ir', root).addEventListener('click', () => openIncidentModal(ctx, { onCreated: draw }));
      $$('[data-open-ir]', root).forEach(b => b.addEventListener('click', () => previewIncident(incidents.find(x => x.id === b.dataset.openIr))));
    }
    draw();
  };

  R.incidentDoc = incidentDoc;
  R.previewIncident = previewIncident;
})(window.RVTI);

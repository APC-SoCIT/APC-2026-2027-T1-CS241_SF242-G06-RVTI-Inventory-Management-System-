/* Small UI helpers shared by every view. */
(function (R) {
  const C = R.config;
  R.esc = s => String(s == null ? '' : s).replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
  R.$ = (sel, root = document) => root.querySelector(sel);
  R.$$ = (sel, root = document) => Array.from(root.querySelectorAll(sel));
  R.money = n => C.currency + Number(n || 0).toLocaleString(undefined, { minimumFractionDigits: 2, maximumFractionDigits: 2 });
  R.moneyPlain = n => Number(n || 0).toLocaleString(undefined, { minimumFractionDigits: 2, maximumFractionDigits: 2 });
  R.fmtDate = d => d ? new Date(d).toLocaleDateString(undefined, { year: 'numeric', month: 'short', day: 'numeric' }) : '';
  R.fmtLongDate = d => {
    if (!d) return '';
    const dt = new Date(String(d).length === 10 ? d + 'T00:00:00' : d);
    return isNaN(dt) ? String(d) : dt.toLocaleDateString('en-US', { year: 'numeric', month: 'long', day: 'numeric' });
  };
  R.fmtSlashDate = d => {
    if (!d) return '';
    const dt = new Date(String(d).length === 10 ? d + 'T00:00:00' : d);
    return isNaN(dt) ? String(d) : `${dt.getMonth() + 1}/${dt.getDate()}/${dt.getFullYear()}`;
  };
  R.fmtDateTime = d => d ? new Date(d).toLocaleString(undefined, { year: 'numeric', month: 'short', day: 'numeric', hour: 'numeric', minute: '2-digit' }) : '';
  R.logoUrl = () => {
    try { return new URL('../rvti_logo.png', window.location.href).href; }
    catch (e) { return '/assets/inventory_app/rvti_logo.png'; }
  };
  R.opts = (list, selected, placeholder) =>
    (placeholder ? `<option value="">${R.esc(placeholder)}</option>` : '') +
    list.map(o => `<option value="${R.esc(o.value)}" ${String(o.value) === String(selected) ? 'selected' : ''}>${R.esc(o.label)}</option>`).join('');

  R.toast = function (msg, type) {
    const el = document.createElement('div');
    el.className = 'toast' + (type === 'error' ? ' error' : '');
    el.textContent = msg;
    R.$('#toasts').appendChild(el);
    setTimeout(() => el.remove(), type === 'error' ? 6000 : 4000);
  };

  R.modal = function ({ title, body, actions = [], wide = false, onClose }) {
    const wrap = document.createElement('div');
    wrap.className = 'modal-wrap';
    wrap.innerHTML = `<div class="modal ${wide ? 'wide' : ''}" role="dialog" aria-modal="true" aria-label="${R.esc(title)}">
      <header><h2>${R.esc(title)}</h2><button class="icon-btn" data-close aria-label="Close">&times;</button></header>
      <div class="modal-body"></div><footer></footer></div>`;
    const bodyEl = R.$('.modal-body', wrap);
    if (typeof body === 'string') bodyEl.innerHTML = body; else bodyEl.appendChild(body);
    const foot = R.$('footer', wrap);
    const handle = { el: wrap, body: bodyEl, buttons: {}, close };
    actions.forEach((a, i) => {
      const b = document.createElement('button');
      b.className = 'btn ' + (a.kind || '');
      b.textContent = a.label;
      b.addEventListener('click', () => a.onClick ? a.onClick(handle, b) : close());
      foot.appendChild(b);
      handle.buttons[a.id || i] = b;
    });
    if (!actions.length) foot.remove();
    function onKey(e) { if (e.key === 'Escape') close(); }
    function close() { wrap.remove(); document.removeEventListener('keydown', onKey); if (onClose) onClose(); }
    R.$('[data-close]', wrap).addEventListener('click', close);
    document.addEventListener('keydown', onKey);
    document.body.appendChild(wrap);
    const first = R.$('input:not([disabled]),select', bodyEl);
    if (first) first.focus();
    return handle;
  };

  R.confirm = ({ title, message, confirmLabel = 'Confirm', danger = false }) => new Promise(resolve => {
    let done = false;
    const finish = v => { if (!done) { done = true; resolve(v); } };
    R.modal({
      title, body: `<p>${R.esc(message)}</p>`,
      onClose: () => finish(false),
      actions: [
        { label: 'Cancel', onClick: m => { finish(false); m.close(); } },
        { label: confirmLabel, kind: danger ? 'danger' : 'primary', onClick: m => { finish(true); m.close(); } }
      ]
    });
  });

  R.table = function (cols, rows, emptyTitle, emptyText) {
    if (!rows.length) return `<div class="empty"><strong>${R.esc(emptyTitle || 'Nothing here yet')}</strong>${R.esc(emptyText || '')}</div>`;
    return `<div class="table-wrap"><table><thead><tr>${cols.map(c => `<th class="${c.num ? 'num' : ''}">${R.esc(c.label)}</th>`).join('')}</tr></thead>
      <tbody>${rows.map(r => `<tr>${cols.map(c => `<td class="${c.num ? 'num' : ''} ${c.cls || ''}">${c.html ? c.html(r) : R.esc(r[c.key])}</td>`).join('')}</tr>`).join('')}</tbody></table></div>`;
  };

  R.printHtml = function (title, html, opts = {}) {
    const f = document.createElement('iframe');
    f.style.cssText = 'position:fixed;right:0;bottom:0;width:0;height:0;border:0';
    document.body.appendChild(f);
    const d = f.contentWindow.document;
    const pageRule = opts.landscape ? '@page{size:A4 landscape;margin:10mm}' : '@page{size:letter portrait;margin:12mm}';
    d.open();
    d.write(`<!doctype html><html><head><meta charset="utf-8"><title>${R.esc(title)}</title><style>
      ${pageRule}
      *{box-sizing:border-box}
      body{font-family:Arial,Helvetica,sans-serif;font-size:11.5px;color:#111;margin:0;padding:12px;background:#fff}
      h1,h2{margin:0 0 6px} table{width:100%;border-collapse:collapse}
      th,td{border:1px solid #111;padding:5px 7px;text-align:left;vertical-align:top}
      .num{text-align:right;font-variant-numeric:tabular-nums}.ctr{text-align:center}
      .top{display:flex;justify-content:space-between;margin-bottom:16px}
      .total-row td{font-weight:bold;border-top:2px solid #111}
      .rvti-paper{background:#fff;color:#111;padding:4px}
      .rvti-si-head,.rvti-dr-head{display:flex;justify-content:space-between;align-items:flex-start;gap:16px;margin-bottom:14px}
      .rvti-brand-block{display:flex;align-items:flex-start;gap:10px}
      .rvti-brand-logo{width:64px;height:auto;object-fit:contain}
      .rvti-company-title{font-size:13px;font-weight:800;text-decoration:underline}
      .rvti-company-sub{font-size:10.5px;font-weight:700}
      .rvti-company-meta{font-size:10.5px}
      .rvti-si-title{font-size:20px;font-weight:800;font-style:italic;text-align:right}
      .rvti-si-no{font-size:15px;font-weight:700;color:#c00000;text-align:center;margin-top:4px}
      .rvti-party-grid{display:grid;grid-template-columns:1fr 1fr;gap:24px;margin-bottom:12px}
      .rvti-bar{background:#0d0d0d;color:#fff;font-weight:700;font-size:11px;padding:2px 6px;margin-bottom:4px;-webkit-print-color-adjust:exact;print-color-adjust:exact}
      .rvti-kv{display:grid;grid-template-columns:115px 1fr;gap:2px 6px;font-size:11px}
      .rvti-dark-th th{background:#2b2b2b;color:#fff;font-weight:700;text-align:center;text-transform:uppercase;-webkit-print-color-adjust:exact;print-color-adjust:exact}
      .rvti-nothing{text-align:center;font-weight:600}
      .rvti-si-footer{display:grid;grid-template-columns:1.05fr 0.95fr;gap:24px;margin-top:12px;align-items:start}
      .rvti-sig-table td{width:50%;height:54px;vertical-align:top;font-size:10.5px}
      .rvti-sig-name{text-align:center;font-weight:600;margin-top:12px;font-size:11px}
      .rvti-tax-grid{width:100%;border-collapse:collapse}
      .rvti-tax-grid td{border:0;padding:2px 4px;font-size:11px}
      .rvti-tax-grid td.val{border-bottom:1px solid #111;text-align:right;min-width:110px}
      .rvti-tax-grid tr.due td.lbl{font-weight:800;padding-top:8px;border-top:2px solid #111}
      .rvti-tax-grid tr.due td.val{font-weight:800;padding-top:8px;border-top:2px solid #111;border-bottom:3px double #111}
      .rvti-payee{text-align:right;margin-top:18px;font-size:11px;font-style:italic}
      .rvti-payee strong{display:block;font-weight:800;font-style:italic}
      .rvti-dr-center{text-align:center;flex:1}
      .rvti-dr-center .co{font-size:17px;font-weight:800}
      .rvti-dr-no{font-size:15px;font-weight:800;margin-top:10px;text-align:right}
      .rvti-dr-meta{display:grid;grid-template-columns:1.2fr 0.8fr;gap:16px;margin:12px 0}
      .rvti-grn-table th{font-size:9px;font-weight:700;text-align:center;padding:4px 3px}
      .rvti-grn-table th.red-hd{color:#dc2626;-webkit-print-color-adjust:exact;print-color-adjust:exact}
      .rvti-grn-table td{font-size:9.5px;padding:4px 3px}
      .rvti-ir{padding:10px 18px;color:#111;font-family:Arial,Helvetica,sans-serif}
      .rvti-ir-head{display:flex;align-items:center;justify-content:center;gap:16px;margin-bottom:14px}
      .rvti-ir-logo{width:84px;height:auto;object-fit:contain}
      .rvti-ir-co{text-align:center}
      .rvti-ir-co-name{font-size:16px;font-weight:800;color:#17365d;letter-spacing:0.02em;line-height:1.2;-webkit-print-color-adjust:exact;print-color-adjust:exact}
      .rvti-ir-co-meta{font-size:11.5px;color:#111;line-height:1.3}
      .rvti-ir-title-wrap{text-align:center;margin:8px 0 18px}
      .rvti-ir-title{font-size:20px;font-weight:800;letter-spacing:0.02em}
      .rvti-ir-sub{font-size:14px;font-weight:700;margin-top:2px}
      .rvti-ir-meta{display:flex;justify-content:space-between;gap:24px;margin-bottom:16px;font-size:12px;font-weight:700}
      .rvti-ir-meta-item{display:flex;align-items:baseline;gap:8px;flex:1}
      .rvti-ir-meta-item .line{flex:1;border-bottom:1px solid #111;min-height:16px;padding:0 4px;font-weight:600}
      .rvti-ir-sec{margin-bottom:12px}
      .rvti-ir-q{font-size:11.5px;font-weight:800;margin-left:16px;margin-bottom:4px}
      .rvti-ir-lines{min-height:88px;line-height:22px;font-size:11.5px;padding:0 4px;background-image:repeating-linear-gradient(to bottom,transparent 0,transparent 21px,#111 21px,#111 22px);-webkit-print-color-adjust:exact;print-color-adjust:exact}
      .rvti-ir-text{white-space:pre-wrap;word-break:break-word}
      .rvti-ir-sigs{display:grid;grid-template-columns:1fr 1fr;gap:60px;margin-top:28px}
      .rvti-ir-sig-lbl{font-size:11.5px;font-weight:800;margin-bottom:24px}
      .rvti-ir-sig-space{border-bottom:1px solid #111;min-height:18px;text-align:center;font-weight:700;font-size:11.5px;padding-bottom:2px}
      .rvti-ir-sig-cap{text-align:center;font-size:11px;margin-top:3px}
    </style></head><body>${html}</body></html>`);
    d.close();
    setTimeout(() => { f.contentWindow.focus(); f.contentWindow.print(); setTimeout(() => f.remove(), 1500); }, 250);
  };

  R.download = function (filename, mime, content) {
    const url = URL.createObjectURL(new Blob([content], { type: mime }));
    const a = document.createElement('a');
    a.href = url; a.download = filename; document.body.appendChild(a); a.click();
    setTimeout(() => { URL.revokeObjectURL(url); a.remove(); }, 500);
  };

  /* Client-side fallback parser mirroring document_scanner.py when backend='mock' */
  function localExtract(docType, text) {
    const grab = (re, def = '') => { const m = text.match(re); return m ? m[1].trim() : def; };
    const today = new Date().toISOString().slice(0, 10);
    if (docType === 'incident_report') {
      return {
        control_no: grab(/CONTROL\s*NO\.?\s*[:\-]?\s*([A-Z0-9\-]+)/i),
        date: grab(/DATE(?:\/PETSA)?\s*[:\-]\s*(\d{4}-\d{2}-\d{2}|\d{1,2}\/\d{1,2}\/\d{2,4})/i, today),
        what: grab(/(?:A\.\s*WHAT[^\n]*\n+|WHAT\s*[:\-]\s*)([^\n]+)/i),
        who: grab(/(?:B\.\s*WHO[^\n]*\n+|WHO\s*[:\-]\s*)([^\n]+)/i),
        when: grab(/(?:C\.\s*WHEN[^\n]*\n+|WHEN\s*[:\-]\s*)([^\n]+)/i),
        where: grab(/(?:D\.\s*WHERE[^\n]*\n+|WHERE\s*[:\-]\s*)([^\n]+)/i),
        why: grab(/(?:E\.\s*WHY[^\n]*\n+|WHY\s*[:\-]\s*)([^\n]+)/i),
        how: grab(/(?:F\.\s*HOW[^\n]*\n+|HOW\s*[:\-]\s*)([^\n]+)/i),
        prepared_by: grab(/PREPARED\s+BY\s*[:\-]\s*([^\n]+)/i),
        received_by: grab(/RECEIVED\s+BY\s*[:\-]\s*([^\n]+)/i)
      };
    }
    return {
      date: grab(/DATE\s*[:\-]\s*(\d{4}-\d{2}-\d{2}|\d{1,2}\/\d{1,2}\/\d{2,4})/i, today),
      sold_to_company: grab(/(?:SOLD\s+TO|CLIENT(?:'S)?\s+NAME|SUPPLIER)\s*[:\-]?\s*([^\n]+)/i),
      sold_to_address: grab(/ADDRESS\s*[:\-]\s*([^\n]+)/i),
      po_no: grab(/P\.?O\.?\s*(?:NO\.?|#)\s*[:\-]?\s*([A-Z0-9\-]+)/i),
      dr_no: grab(/D\.?R\.?\s*(?:NO\.?|#)\s*[:\-]?\s*([A-Z0-9\-]+)/i),
      terms: grab(/TERMS?\s*[:\-]\s*([^\n]+)/i),
      project: grab(/PROJECT(?:\s+NAME)?\s*[:\-]\s*([^\n]+)/i),
      remarks: grab(/REMARKS?\s*[:\-]\s*([^\n]+)/i)
    };
  }

  R.openScanModal = function (docType, onDraftReady) {
    const m = R.modal({
      title: 'Scan Document to Editable Draft',
      body: `
        <p class="muted" style="margin-bottom:10px">Upload a scanned document (PDF, image, or text) or paste extracted text. Fields will auto-fill as an <strong>unapproved draft</strong> that you can edit before saving.</p>
        <div class="field"><label for="scan-file">Upload document file</label><input id="scan-file" type="file" accept=".txt,.csv,.pdf,.png,.jpg,.jpeg,.webp"></div>
        <div class="field"><label for="scan-text">Or paste document text</label><textarea id="scan-text" rows="6" placeholder="Paste text from scanned form..."></textarea></div>
        <div class="field hidden" id="scan-err" role="alert"><span class="err"></span></div>`,
      actions: [
        { label: 'Cancel' },
        {
          id: 'scanGo', label: 'Scan & Auto-Fill Draft', kind: 'primary',
          onClick: async (modal, btn) => {
            const fileEl = R.$('#scan-file', modal.el);
            const textEl = R.$('#scan-text', modal.el);
            const errEl = R.$('#scan-err', modal.el);
            errEl.classList.add('hidden');
            btn.disabled = true;
            try {
              const file = fileEl.files && fileEl.files[0];
              let b64 = '', fname = file ? file.name : '';
              let rawText = (textEl.value || '').trim();
              if (file && !rawText) {
                b64 = await new Promise((res, rej) => {
                  const r = new FileReader();
                  r.onload = () => res(String(r.result || ''));
                  r.onerror = () => rej(new Error('Could not read file.'));
                  r.readAsDataURL(file);
                });
                if (fname.match(/\.(txt|csv)$/i)) {
                  rawText = await file.text();
                }
              }
              if (!rawText && !b64) throw new Error('Select a file or paste document text first.');
              let draft;
              if (C.backend === 'frappe') {
                const resp = await fetch((C.frappeBaseUrl || '') + '/api/method/inventory_app.document_scanner.scan_document_to_draft', {
                  method: 'POST', credentials: 'include',
                  headers: { 'Content-Type': 'application/json', 'X-Frappe-CSRF-Token': window.csrf_token || (window.frappe && window.frappe.csrf_token) || '' },
                  body: JSON.stringify({ doc_type: docType, raw_text: rawText, content_base64: b64, file_name: fname })
                });
                const json = await resp.json();
                draft = json.message || json;
                if (draft.status === 'error') throw new Error(draft.message);
              } else {
                const textForParse = rawText || ('Uploaded file: ' + fname);
                draft = { status: 'Draft', approved: false, auto_filled: true, editable: true, doc_type: docType, fields: localExtract(docType, textForParse) };
              }
              modal.close();
              R.toast('Draft auto-filled (unapproved). Review and edit before saving.');
              if (onDraftReady) onDraftReady(draft);
            } catch (e) {
              R.$('.err', errEl).textContent = e.message;
              errEl.classList.remove('hidden');
              btn.disabled = false;
            }
          }
        }
      ]
    });
    return m;
  };

  R.views = R.views || {};
})(window.RVTI);

/* Small UI helpers shared by every view. */
(function (R) {
  const C = R.config;
  R.esc = s => String(s == null ? '' : s).replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
  R.$ = (sel, root = document) => root.querySelector(sel);
  R.$$ = (sel, root = document) => Array.from(root.querySelectorAll(sel));
  R.money = n => C.currency + Number(n || 0).toLocaleString(undefined, { minimumFractionDigits: 2, maximumFractionDigits: 2 });
  R.fmtDate = d => d ? new Date(d).toLocaleDateString(undefined, { year: 'numeric', month: 'short', day: 'numeric' }) : '';
  R.fmtDateTime = d => d ? new Date(d).toLocaleString(undefined, { year: 'numeric', month: 'short', day: 'numeric', hour: 'numeric', minute: '2-digit' }) : '';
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

  R.printHtml = function (title, html) {
    const f = document.createElement('iframe');
    f.style.cssText = 'position:fixed;right:0;bottom:0;width:0;height:0;border:0';
    document.body.appendChild(f);
    const d = f.contentWindow.document;
    d.open();
    d.write(`<!doctype html><html><head><meta charset="utf-8"><title>${R.esc(title)}</title><style>
      body{font-family:Arial,Helvetica,sans-serif;font-size:12px;color:#14213D;margin:24px}
      h1,h2{margin:0 0 6px} table{width:100%;border-collapse:collapse;margin-top:12px}
      th{text-align:left;border-bottom:2px solid #14213D;padding:6px} td{border-bottom:1px solid #ccd;padding:6px}
      .num{text-align:right}.top{display:flex;justify-content:space-between;margin-bottom:16px}
      .total-row td{font-weight:bold;border-top:2px solid #14213D}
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

  R.views = R.views || {};
})(window.RVTI);

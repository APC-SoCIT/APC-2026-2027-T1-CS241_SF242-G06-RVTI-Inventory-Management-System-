(function() {
  var root = document.documentElement,
    key = 'theme-' + (document.body.dataset.app || 'app');

  try {
    var s = localStorage.getItem(key);
    if (s) root.dataset.theme = s;
  } catch (e) {}

  document.querySelectorAll('[data-theme-toggle]').forEach(function(b) {
    b.addEventListener('click', function() {
      var t = root.dataset.theme === 'dark' ? 'light' : 'dark';
      root.dataset.theme = t;
      try {
        localStorage.setItem(key, t);
      } catch (e) {}
    });
  });

  document.querySelectorAll('[data-burger]').forEach(function(b) {
    b.addEventListener('click', function() {
      document.body.classList.toggle('nav-open');
    });
  });

  document.addEventListener('click', function(e) {
    if (document.body.classList.contains('nav-open') && !e.target.closest('.sb,[data-burger]')) {
      document.body.classList.remove('nav-open');
    }
  });

  // table search and status filter
  document.querySelectorAll('[data-table]').forEach(function(t) {
    var id = t.dataset.table,
      q = document.querySelector('[data-search="' + id + '"]'),
      chips = document.querySelectorAll('[data-chip="' + id + '"]'),
      st = 'all';

    function run() {
      var v = (q && q.value || '').toLowerCase();
      t.querySelectorAll('tbody tr').forEach(function(r) {
        var ok = (!v || r.textContent.toLowerCase().indexOf(v) > -1) && (st === 'all' || r.dataset.status === st);
        r.hidden = !ok;
      });
    }

    if (q) q.addEventListener('input', run);

    chips.forEach(function(c) {
      c.addEventListener('click', function() {
        chips.forEach(function(x) {
          x.setAttribute('aria-pressed', 'false');
        });
        c.setAttribute('aria-pressed', 'true');
        st = c.dataset.value;
        run();
      });
    });

    t.querySelectorAll('th[data-sort]').forEach(function(th, i) {
      th.addEventListener('click', function() {
        var idx = [].indexOf.call(th.parentNode.children, th),
          tb = t.querySelector('tbody'),
          rows = [].slice.call(tb.rows),
          dir = th.dataset.dir === 'asc' ? -1 : 1;

        th.dataset.dir = dir === 1 ? 'asc' : 'desc';

        rows.sort(function(a, b) {
          var x = a.cells[idx].dataset.v || a.cells[idx].textContent,
            y = b.cells[idx].dataset.v || b.cells[idx].textContent,
            nx = parseFloat(x),
            ny = parseFloat(y);
          return (isNaN(nx) || isNaN(ny) ? x.localeCompare(y) : nx - ny) * dir;
        });

        rows.forEach(function(r) {
          tb.appendChild(r);
        });
      });
    });
  });

  // select all
  document.querySelectorAll('[data-all]').forEach(function(a) {
    a.addEventListener('change', function() {
      a.closest('table').querySelectorAll('tbody input[type=checkbox]').forEach(function(c) {
        c.checked = a.checked;
      });
    });
  });

  // tabs
  document.querySelectorAll('[data-tabs]').forEach(function(w) {
    var bs = w.querySelectorAll('.tabs button'),
      ps = w.querySelectorAll('[data-panel]');

    bs.forEach(function(b, i) {
      b.addEventListener('click', function() {
        bs.forEach(function(x) {
          x.setAttribute('aria-selected', 'false');
        });
        b.setAttribute('aria-selected', 'true');
        ps.forEach(function(p, j) {
          p.hidden = j !== i;
        });
      });
    });
  });

  // toggles
  document.querySelectorAll('.tg').forEach(function(t) {
    t.addEventListener('click', function() {
      t.setAttribute('aria-checked', t.getAttribute('aria-checked') === 'true' ? 'false' : 'true');
    });
  });

  // demo forms
  document.querySelectorAll('form[data-demo]').forEach(function(f) {
    f.addEventListener('submit', function(e) {
      e.preventDefault();
      var b = f.querySelector('[type=submit]');
      if (b) {
        var o = b.textContent;
        b.textContent = 'Saved';
        setTimeout(function() {
          b.textContent = o;
        }, 1400);
      }
    });
  });
})();

  const overviewData = {
    '6m': {
      labels: ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun'],
      values: [1137, 1426, 964, 1278, 1092, 1348]
    },
    '12m': {
      labels: ['Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'],
      values: [1210, 1390, 1180, 1450, 1310, 1480]
    }
  };

  function renderChart(period) {
    const svg = document.getElementById('inventoryChart');
    const { labels, values } = overviewData[period];
    const min = 900, max = 1500;
    const x0 = 54, x1 = 620, y0 = 20, y1 = 205;
    const w = x1 - x0, h = y1 - y0;

    let out = '';
    for (let v = 900; v <= 1500; v += 100) {
      const y = y1 - ((v - min) / (max - min)) * h;
      out += `<line x1="${x0}" x2="${x1}" y1="${y}" y2="${y}" style="stroke:var(--line)"/>`;
      out += `<text x="44" y="${y + 4}" text-anchor="end">${v.toLocaleString()}</text>`;
    }

    const pts = values.map((val, i) => ({
      x: x0 + (i / (values.length - 1)) * w,
      y: y1 - ((val - min) / (max - min)) * h,
      val,
      label: labels[i]
    }));

    const line = pts.map((p, i) => `${i === 0 ? 'M' : 'L'}${p.x.toFixed(1)},${p.y.toFixed(1)}`).join(' ');
    const area = `${line} L${pts[pts.length - 1].x.toFixed(1)},${y1} L${pts[0].x.toFixed(1)},${y1} Z`;

    out += `<path d="${area}" style="fill:var(--c1);opacity:.10"/>`;
    out += `<path d="${line}" style="fill:none;stroke:var(--c1);stroke-width:2.2" stroke-linejoin="round" stroke-linecap="round"/>`;

    pts.forEach((p) => {
      out += `<circle cx="${p.x}" cy="${p.y}" r="3.5" style="fill:var(--c1)"/>`;
      out += `<text x="${p.x}" y="${p.val < 1000 ? p.y + 15 : p.y - 8}" text-anchor="middle">${p.val.toLocaleString()}</text>`;
      out += `<text x="${p.x}" y="230" text-anchor="middle">${p.label}</text>`;
    });

    svg.innerHTML = out;
  }

  renderChart('6m');
  document.getElementById('overviewRange').addEventListener('change', (e) => renderChart(e.target.value));

  document.getElementById('dashboardSearch').addEventListener('input', (e) => {
    const q = e.target.value.toLowerCase();
    document.querySelectorAll('#itemSoldTable tbody tr').forEach((r) => {
      r.style.display = r.textContent.toLowerCase().includes(q) ? '' : 'none';
    });
    document.querySelectorAll('#recentActivityList li').forEach((li) => {
      li.style.display = li.textContent.toLowerCase().includes(q) ? '' : 'none';
    });
  });

  (function () {
  function initInventoryActions() {
    const table = document.querySelector('[data-table="products"]');
    if (!table) return;

    const tbody = table.querySelector('tbody');
    if (!tbody) return;

    const headers = Array.from(table.querySelectorAll('thead th'));
    function getColIndex(label) {
      return headers.findIndex((th) => th.textContent.trim().toLowerCase() === label.toLowerCase());
    }

    const stockIdx = getColIndex('Stock Quantity') !== -1 ? getColIndex('Stock Quantity') : 6;
    const reorderIdx = getColIndex('Reorder level') !== -1 ? getColIndex('Reorder level') : 7;
    const statusIdx = getColIndex('Status') !== -1 ? getColIndex('Status') : 8;

    const bulkInput =
      document.querySelector('input[aria-label="Bulk Quantity"]') ||
      document.querySelector('[data-bulk-qty]');

    const bulkBtn =
      document.querySelector('[data-bulk-update]') ||
      Array.from(document.querySelectorAll('button')).find(
        (btn) => btn.textContent.trim().toLowerCase() === 'bulk update quantity'
      );

    function parseNumber(val) {
      const cleaned = String(val ?? '').replace(/[^0-9.-]/g, '');
      const num = Number(cleaned);
      return Number.isFinite(num) ? num : 0;
    }

    function formatInt(num) {
      return Math.max(0, Math.round(num)).toLocaleString('en-US');
    }

    function getRowQuantityInput(row) {
      return (
        row.querySelector('td:last-child input[type="number"]') ||
        row.querySelector('td:last-child input')
      );
    }

    function syncRowStatus(row, qty) {
      const cells = row.querySelectorAll('td');
      const stockCell = cells[stockIdx];
      const reorderCell = cells[reorderIdx];
      const statusCell = cells[statusIdx];
      if (!stockCell || !reorderCell || !statusCell) return;

      const reorderLevel = parseNumber(reorderCell.dataset.v || reorderCell.textContent);
      let pill = statusCell.querySelector('.pill');
      if (!pill) {
        pill = document.createElement('span');
        pill.className = 'pill';
        statusCell.textContent = '';
        statusCell.appendChild(pill);
      }

      pill.classList.remove('p-good', 'p-warn', 'p-bad');

      if (qty <= 0) {
        row.dataset.status = 'Out of stock';
        pill.classList.add('p-bad');
        pill.textContent = 'Reorder';
      } else if (qty <= reorderLevel) {
        row.dataset.status = 'Low Stock';
        pill.classList.add('p-warn');
        pill.textContent = 'Low Stock';
      } else {
        row.dataset.status = 'In stock';
        pill.classList.add('p-good');
        pill.textContent = 'In stock';
      }

      stockCell.dataset.v = String(qty);
      stockCell.textContent = formatInt(qty);
    }

    function updateRowQuantity(row, rawQty) {
      const qty = Math.max(0, parseNumber(rawQty));
      syncRowStatus(row, qty);

      const editInput = getRowQuantityInput(row);
      if (editInput) {
        editInput.value = String(qty);
      }
    }

    tbody.addEventListener('click', (e) => {
      const btn = e.target.closest('button');
      if (!btn || !tbody.contains(btn)) return;

      const label = btn.textContent.trim().toLowerCase();
      const aria = (btn.getAttribute('aria-label') || '').toLowerCase();
      const row = btn.closest('tr');
      if (!row) return;

      if (label === 'save' || aria.startsWith('save')) {
        e.preventDefault();
        const input = getRowQuantityInput(row);
        if (input) {
          updateRowQuantity(row, input.value);
        }
        return;
      }

      if (
        aria.startsWith('delete') ||
        aria.includes('delete') ||
        label === 'delete' ||
        btn.hasAttribute('data-delete')
      ) {
        e.preventDefault();
        row.remove();
      }
    });

    if (bulkBtn && bulkInput) {
      bulkBtn.addEventListener('click', (e) => {
        e.preventDefault();
        const bulkQty = Math.max(0, parseNumber(bulkInput.value));
        const checkedBoxes = Array.from(
          tbody.querySelectorAll('input[type="checkbox"]:checked')
        );

        checkedBoxes.forEach((box) => {
          const row = box.closest('tr');
          if (row) {
            updateRowQuantity(row, bulkQty);
          }
        });
      });
    }
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', initInventoryActions);
  } else {
    initInventoryActions();
  }
})();

document.querySelectorAll('[data-toggle-password]').forEach((btn) => {
  btn.addEventListener('click', () => {
    const input = btn.closest('.field')?.querySelector('input[type="password"], input[type="text"]');
    if (!input) return;
    input.type = input.type === 'password' ? 'text' : 'password';
  });
});

const now = new Date();
  const formatted = now.toLocaleDateString('en-US', {
    month: 'short',
    day: 'numeric',
    year: 'numeric'
  }) + ' • ' + now.toLocaleTimeString('en-US', {
    hour: 'numeric',
    minute: '2-digit'
  });
  document.getElementById('lastUpdated').textContent = `Last updated: ${formatted}`;

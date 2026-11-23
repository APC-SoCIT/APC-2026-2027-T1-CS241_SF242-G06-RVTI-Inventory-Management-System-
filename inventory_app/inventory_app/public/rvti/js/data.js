/* Data layer. Every method is async so it can be swapped for Frappe calls later.
   Mock mode keeps everything in localStorage ("rvti.db.v2"). Clear it to reset the demo. */
(function (R) {
  const C = R.config;
  const KEY = 'rvti.db.v2', SESSION = 'rvti.session';

  R.ROLES = {
    purchasing: 'Head of Purchasing',
    sales: 'Head of Sales',
    accounting: 'Head of Accounting',
    warehouse: 'Warehousing Officer'
  };
  // Role-based access control (UC-01). Edit here to change who sees what.
  R.PERMS = {
    purchasing: ['dashboard', 'inventory', 'inventory.edit', 'grn', 'po', 'invoice', 'reports'],
    warehouse: ['dashboard', 'inventory', 'inventory.edit', 'reports'],
    sales: ['dashboard', 'invoice', 'reports'],
    accounting: ['dashboard', 'invoice', 'reports']
  };
  R.can = (user, perm) => {
    if (!user) return false;
    if (user.role === 'admin' || user.role === 'RVTI Admin' || user.is_admin) return true;
    return (R.PERMS[user.role] || []).includes(perm);
  };

  const today = () => new Date().toISOString().slice(0, 10);
  const daysAgo = n => new Date(Date.now() - n * 864e5).toISOString().slice(0, 10);
  const nowIso = () => new Date().toISOString();
  const pad = (n, w = 4) => String(n).padStart(w, '0');
  const norm = s => String(s).toLowerCase().replace(/[^a-z0-9]/g, '');
  const fail = msg => { throw new Error(msg); };

  function seed() {
    const year = new Date().getFullYear();
    return {
      users: [
        { email: 'purchasing@rvti.test', name: 'Paolo Reyes', role: 'purchasing', password: 'demo1234' },
        { email: 'sales@rvti.test', name: 'Sofia Mendoza', role: 'sales', password: 'demo1234' },
        { email: 'accounting@rvti.test', name: 'Andrea Cruz', role: 'accounting', password: 'demo1234' },
        { email: 'warehouse@rvti.test', name: 'Miguel Santos', role: 'warehouse', password: 'demo1234' }
      ],
      suppliers: [
        { id: 'SUP-01', name: 'JHELET GENERAL MERCHANDISING INC.' },
        { id: 'SUP-02', name: 'MEGATRENDS I & C CORPORATION' },
        { id: 'SUP-03', name: 'ORANGE RESOURCES INC.' },
        { id: 'SUP-04', name: 'EEI BUSINESS SOLUTION INC.' }
      ],
      items: [
        { code: 'AGG-RDX-001', name: 'Radmyx Concentrate (20kg)', category: 'Aggregates', unit: 'pail', qty: 15, reorder: 25, price: 5400, cost: 4200, estSellingCost: 200, supplier: 'SUP-01' },
        { code: 'AGG-VND-001', name: 'Vandex Plug Rapid Mortar (15kg)', category: 'Aggregates', unit: 'pail', qty: 45, reorder: 20, price: 1850, cost: 1350, estSellingCost: 90, supplier: 'SUP-01' },
        { code: 'AGG-SND-001', name: 'Fine Aggregates S-1 Sand', category: 'Aggregates', unit: 'm³', qty: 180, reorder: 50, price: 1200, cost: 850, estSellingCost: 50, supplier: 'SUP-03' },
        { code: 'AGG-CMN-001', name: 'Portland Cement Type 1 (40kg)', category: 'Aggregates', unit: 'bag', qty: 600, reorder: 150, price: 280, cost: 215, estSellingCost: 14, supplier: 'SUP-03' },
        { code: 'FLD-DCK-001', name: 'PU Deckseal MS-300', category: 'Fluids', unit: 'pail', qty: 35, reorder: 20, price: 4600, cost: 3600, estSellingCost: 180, supplier: 'SUP-02' },
        { code: 'FLD-BYS-001', name: 'Boysen Wallguard Elastomeric (16L)', category: 'Fluids', unit: 'tin', qty: 28, reorder: 15, price: 3250, cost: 2550, estSellingCost: 120, supplier: 'SUP-03' },
        { code: 'FLD-OPT-001', name: 'Optimastic PU Coating (25kg)', category: 'Fluids', unit: 'drum', qty: 8, reorder: 12, price: 5800, cost: 4650, estSellingCost: 250, supplier: 'SUP-02' },
        { code: 'FLD-DRY-001', name: 'Dryseal Silicone Sealer (20L)', category: 'Fluids', unit: 'drum', qty: 18, reorder: 10, price: 3950, cost: 3100, estSellingCost: 150, supplier: 'SUP-04' },
        { code: 'SYN-BND-001', name: 'Concrete Bonding Epoxy LV-10', category: 'Synthetics', unit: 'set', qty: 42, reorder: 20, price: 2100, cost: 1600, estSellingCost: 80, supplier: 'SUP-04' },
        { code: 'SYN-WST-001', name: 'Volclay RX-101 Waterstop (box)', category: 'Synthetics', unit: 'box', qty: 22, reorder: 15, price: 3850, cost: 2950, estSellingCost: 160, supplier: 'SUP-04' },
        { code: 'SYN-MEM-001', name: 'SBS Torch-On Waterproofing Membrane', category: 'Synthetics', unit: 'roll', qty: 65, reorder: 25, price: 4200, cost: 3350, estSellingCost: 150, supplier: 'SUP-02' },
        { code: 'SYN-MEM-002', name: 'SBS Torch On Waterproofing Membrane', category: 'Synthetics', unit: 'roll', qty: 10, reorder: 15, price: 4200, cost: 3350, estSellingCost: 150, supplier: 'SUP-02' }
      ],
      pos: [
        { id: 'PO-26-0001', date: daysAgo(9), supplier: 'SUP-01', status: 'Received', source: 'Manual', by: 'purchasing@rvti.test',
          lines: [{ code: 'AGG-RDX-001', qty: 20, received: 20 }] },
        { id: 'PO-26-0002', date: daysAgo(2), supplier: 'SUP-02', status: 'Submitted', source: 'AI', by: 'purchasing@rvti.test',
          lines: [{ code: 'FLD-OPT-001', qty: 15, received: 0 }] }
      ],
      grns: [
        { id: 'GRN-26-0001', po: 'PO-26-0001', date: daysAgo(6), ackAt: new Date(Date.now() - 6 * 864e5).toISOString(), by: 'purchasing@rvti.test',
          lines: [{ code: 'AGG-RDX-001', expected: 20, accepted: 20 }] }
      ],
      invoices: [
        { id: `${C.invoicePrefix}-${year}-0001`, date: daysAgo(5), customer: 'Weltanchaung Corporation', by: 'sales@rvti.test', total: 46000,
          lines: [{ code: 'FLD-DCK-001', name: 'PU Deckseal MS-300', qty: 10, price: 4600 }] },
        { id: `${C.invoicePrefix}-${year}-0002`, date: daysAgo(1), customer: 'Engr. Jonas Alejo (Ilo-Ilo Residences)', by: 'accounting@rvti.test', total: 16800,
          lines: [{ code: 'SYN-BND-001', name: 'Concrete Bonding Epoxy LV-10', qty: 8, price: 2100 }] }
      ],
      dismissed: []
    };
  }

  let DB;
  function load() {
    try { const raw = localStorage.getItem(KEY); if (raw) return JSON.parse(raw); } catch (e) { /* fall through */ }
    const d = seed(); persist(d); return d;
  }
  function persist(d) { try { localStorage.setItem(KEY, JSON.stringify(d || DB)); } catch (e) { /* in-memory only */ } }
  const db = () => (DB || (DB = load()));
  const clone = o => JSON.parse(JSON.stringify(o));
  const pub = u => ({ email: u.email, name: u.name, role: u.role });

  function openPoCodes() {
    const set = new Set();
    db().pos.filter(p => p.status === 'Submitted' || p.status === 'Partially Received')
      .forEach(p => p.lines.forEach(l => { if (l.qty - l.received > 0) set.add(l.code); }));
    return set;
  }

  // AI Assistant (advisory only): nothing here changes data, it only proposes.
  function computeFlags() {
    const d = db(), flags = [], onOrder = openPoCodes();
    d.items.forEach(i => {
      if (i.qty <= i.reorder && !onOrder.has(i.code)) flags.push({ id: 'reorder:' + i.code, type: 'reorder', codes: [i.code] });
    });
    const groups = {};
    d.items.forEach(i => { (groups[norm(i.name)] = groups[norm(i.name)] || []).push(i.code); });
    Object.values(groups).filter(g => g.length > 1).forEach(g => {
      g.sort(); flags.push({ id: 'dup:' + g.join('+'), type: 'duplicate', codes: g });
    });
    return flags.filter(f => !d.dismissed.includes(f.id));
  }

  const mock = {
    auth: {
      async login(email, password) {
        const u = db().users.find(x => x.email === String(email).trim().toLowerCase() && x.password === password);
        if (!u) fail('The email or password is incorrect. Check both and try again.');
        sessionStorage.setItem(SESSION, u.email);
        return pub(u);
      },
      async register({ name, email, role, password }) {
        email = String(email || '').trim().toLowerCase();
        if (db().users.some(u => u.email === email)) fail('An account with this email already exists. Sign in or use a different email.');
        db().users.push({ name: name.trim(), email, role, password });
        persist();
        return pub({ name, email, role });
      },
      async current() {
        const email = sessionStorage.getItem(SESSION);
        const u = email && db().users.find(x => x.email === email);
        return u ? pub(u) : null;
      },
      async logout() { sessionStorage.removeItem(SESSION); R.cache = {}; }
    },

    suppliers: { async list() { return clone(db().suppliers); } },

    items: {
      async list() { return clone(db().items); },
      async save(item, isNew) {
        const d = db();
        const code = String(item.code || '').trim().toUpperCase();
        if (!code) fail('Enter an item code.');
        if (!String(item.name || '').trim()) fail('Enter an item name.');
        if (!item.category || !String(item.category).trim()) fail('Enter a category.');
        if (!item.supplier || !d.suppliers.some(s => s.id === item.supplier)) fail('Choose a supplier.');
        const qty = Number(item.qty), reorder = Number(item.reorder), price = Number(item.price);
        if (!Number.isInteger(qty) || qty < 0) fail('Quantity must be a whole number, 0 or more.');
        if (!Number.isInteger(reorder) || reorder < 0) fail('Reorder level must be a whole number, 0 or more.');
        if (!(price >= 0) || item.price === '') fail('Enter a unit price of 0 or more.');
        const rec = { code, name: item.name.trim(), category: item.category.trim(), unit: (item.unit || 'pc').trim(), qty, reorder, price, supplier: item.supplier };
        const idx = d.items.findIndex(i => i.code === code);
        if (isNew) { if (idx >= 0) fail(`Item code ${code} is already in use.`); d.items.push(rec); }
        else { if (idx < 0) fail('That item no longer exists.'); d.items[idx] = rec; }
        persist(); return clone(rec);
      },
      async remove(code) { const d = db(); d.items = d.items.filter(i => i.code !== code); persist(); },
      async merge(keep, drop) {
        const d = db(), a = d.items.find(i => i.code === keep), b = d.items.find(i => i.code === drop);
        if (!a || !b) fail('One of the items no longer exists.');
        a.qty += b.qty; d.items = d.items.filter(i => i.code !== drop); persist();
      }
    },

    flags: {
      async list() { return computeFlags(); },
      async dismiss(id) { const d = db(); if (!d.dismissed.includes(id)) d.dismissed.push(id); persist(); }
    },

    pos: {
      async list() { return clone(db().pos).sort((a, b) => b.id.localeCompare(a.id)); },
      // AI-generated initial order suggestions, grouped by supplier. Not saved anywhere.
      async suggest() {
        const d = db(), onOrder = openPoCodes(), bySup = {};
        d.items.forEach(i => {
          if (i.qty > i.reorder || onOrder.has(i.code) || d.dismissed.includes('reorder:' + i.code)) return;
          const qty = Math.max(1, Math.ceil(i.reorder * C.reorderTargetMultiplier - i.qty));
          (bySup[i.supplier] = bySup[i.supplier] || []).push({ code: i.code, qty });
        });
        return Object.keys(bySup).map(s => ({ supplier: s, lines: bySup[s], source: 'AI' }));
      },
      async create(po, user) {
        const d = db();
        if (!po.supplier) fail('Choose a supplier.');
        if (!po.lines.length) fail('Add at least one item.');
        const seen = new Set();
        po.lines.forEach(l => {
          if (!l.code) fail('Choose an item on every line.');
          if (seen.has(l.code)) fail(`${l.code} appears twice. Combine the quantities into one line.`);
          seen.add(l.code);
          if (!Number.isInteger(Number(l.qty)) || Number(l.qty) < 1) fail(`Enter a whole-number quantity for ${l.code}.`);
        });
        const rec = {
          id: 'PO-' + pad(d.pos.length + 1), date: today(), supplier: po.supplier, status: 'Submitted',
          source: po.source || 'Manual', by: user.email, lines: po.lines.map(l => ({ code: l.code, qty: Number(l.qty), received: 0 }))
        };
        d.pos.push(rec); persist(); return clone(rec);
      }
    },

    grns: {
      async list() { return clone(db().grns).sort((a, b) => b.id.localeCompare(a.id)); },
      async acknowledge({ po, lines, discrepancyConfirmed }, user) {
        const d = db(), p = d.pos.find(x => x.id === po);
        if (!p || !['Submitted', 'Partially Received'].includes(p.status)) fail('That purchase order is not waiting for goods.');
        let mismatch = false;
        lines.forEach(l => {
          if (!Number.isInteger(l.accepted) || l.accepted < 0) fail(`Enter a whole-number accepted quantity for ${l.code}.`);
          if (l.accepted !== l.expected) mismatch = true;
        });
        if (mismatch && !discrepancyConfirmed) fail('Quantities differ from the purchase order. Confirm the discrepancy to continue.');
        lines.forEach(l => {
          const pl = p.lines.find(x => x.code === l.code), it = d.items.find(i => i.code === l.code);
          if (pl) pl.received += l.accepted;
          if (it) it.qty += l.accepted;
        });
        p.status = p.lines.every(l => l.received >= l.qty) ? 'Received' : 'Partially Received';
        const rec = { id: 'GRN-' + pad(d.grns.length + 1), po, date: today(), ackAt: nowIso(), by: user.email, lines: clone(lines) };
        d.grns.push(rec); persist(); return clone(rec);
      }
    },

    invoices: {
      async list() { return clone(db().invoices).sort((a, b) => b.id.localeCompare(a.id)); },
      async create({ customer, lines }, user) {
        const d = db();
        if (!String(customer || '').trim()) fail('Enter the customer name.');
        if (!lines.length) fail('Add at least one item.');
        const seen = new Set(), out = [];
        lines.forEach(l => {
          const it = d.items.find(i => i.code === l.code);
          if (!it) fail('Choose an item on every line.');
          if (seen.has(l.code)) fail(`${l.code} appears twice. Combine the quantities into one line.`);
          seen.add(l.code);
          const qty = Number(l.qty), price = Number(l.price);
          if (!Number.isInteger(qty) || qty < 1) fail(`Enter a whole-number quantity for ${it.name}.`);
          if (!(price >= 0)) fail(`Enter a price for ${it.name}.`);
          if (qty > it.qty) fail(`Only ${it.qty} ${it.unit} of ${it.name} in stock. Lower the quantity.`);
          out.push({ code: it.code, name: it.name, qty, price });
        });
        out.forEach(l => { d.items.find(i => i.code === l.code).qty -= l.qty; });
        const year = new Date().getFullYear(), prefix = `${C.invoicePrefix}-${year}-`;
        const n = d.invoices.filter(i => i.id.startsWith(prefix)).length + 1;
        const rec = { id: prefix + pad(n), date: today(), customer: customer.trim(), by: user.email, total: out.reduce((s, l) => s + l.qty * l.price, 0), lines: out };
        d.invoices.push(rec); persist(); return clone(rec);
      }
    },

    resetDemo() { DB = seed(); persist(); }
  };

  R.mockApi = mock;
  R.api = mock; // app.js swaps this to the Frappe adapter when config.backend === 'frappe'
  R.cache = {};
})(window.RVTI);

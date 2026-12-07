/* Data layer. Every method is async so it can be swapped for Frappe calls later.
   Mock mode keeps everything in localStorage ("rvti.db.v3"). Clear it to reset the demo. */
(function (R) {
  const C = R.config;
  const KEY = 'rvti.db.v3', SESSION = 'rvti.session';

  R.ROLES = {
    purchasing: 'Head of Purchasing',
    sales: 'Head of Sales',
    accounting: 'Head of Accounting',
    warehouse: 'Warehousing Officer'
  };
  // Role-based access control (UC-01). Head of Purchasing has full access; others see only their work tabs.
  R.PERMS = {
    purchasing: ['dashboard', 'inventory', 'inventory.edit', 'grn', 'po', 'invoice', 'dr', 'incident', 'reports', 'analytics', 'ai', 'scanner'],
    warehouse: ['dashboard', 'inventory', 'inventory.edit', 'grn', 'dr', 'incident', 'reports', 'scanner'],
    sales: ['dashboard', 'invoice', 'dr', 'incident', 'reports', 'scanner'],
    accounting: ['dashboard', 'invoice', 'dr', 'incident', 'reports', 'analytics', 'scanner']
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
    const year = new Date().getFullYear(), yy = String(year).slice(-2);
    const invPrefix = C.invoicePrefix ? `${C.invoicePrefix}-${yy}-` : `${yy}-`;
    return {
      users: [
        { email: 'purchasing@rvti.test', name: 'Paolo Reyes', role: 'purchasing', password: 'demo1234' },
        { email: 'sales@rvti.test', name: 'Catalina M. Alcantara', role: 'sales', password: 'demo1234' },
        { email: 'accounting@rvti.test', name: 'Andrea Cruz', role: 'accounting', password: 'demo1234' },
        { email: 'warehouse@rvti.test', name: 'Miguel Santos', role: 'warehouse', password: 'demo1234' }
      ],
      suppliers: [
        { id: 'SUP-01', name: 'JHELET GENERAL MERCHANDISING INC.', address: 'Metro Manila, Philippines', tin: '102-345-678-000', contactNo: '+63 2 8534 1122' },
        { id: 'SUP-02', name: 'MEGATRENDS I & C CORPORATION', address: 'Quezon City, Metro Manila', tin: '205-876-543-000', contactNo: '+63 2 8721 9876' },
        { id: 'SUP-03', name: 'ORANGE RESOURCES INC.', address: 'Pasig City, Metro Manila', tin: '311-456-789-000', contactNo: '+63 2 8842 5566' },
        { id: 'SUP-04', name: 'EEI BUSINESS SOLUTION INC.', address: '12 Manggahan St., Bagumbayan, Quezon City', tin: '412-789-012-000', contactNo: '+63 2 8687 4000' }
      ],
      customers: [
        {
          id: 'CUST-01', name: 'WELTANCHAUNG CORPORATION',
          address: '192 A Luna St. Brgy Poblacion Mandaluyong',
          contactPerson: 'NAKITA GONZAGA', contactNo: '85323782',
          deliverAddress: '192 A Luna St. Brgy Poblacion Mandaluyong',
          deliverContact: 'CHARISMA DELLOMES', deliverPhone: '85323782',
          project: 'Mandaluyong Supply', terms: '30 DAYS'
        },
        {
          id: 'CUST-02', name: 'ENGR. JONAS ALEJO',
          address: 'QUEZON CITY',
          contactPerson: 'ENGR. JONAS ALEJO', contactNo: '+63 917 555 1234',
          deliverAddress: 'QUEZON CITY',
          deliverContact: 'ENGR. JONAS ALEJO', deliverPhone: '+63 917 555 1234',
          project: 'ILO-ILO RESIDENCES', terms: 'DEBIT MEMO'
        },
        {
          id: 'CUST-03', name: 'METRO BUILDERS CORP.',
          address: '25F BDO Tower, Makati Avenue, Makati City',
          contactPerson: 'Engr. Paolo Villanueva', contactNo: '+63 917 123 4567',
          deliverAddress: 'BGC North Block Project Site, Taguig',
          deliverContact: 'Engr. Paolo Villanueva', deliverPhone: '+63 917 123 4567',
          project: 'BGC North Block', terms: '30 DAYS'
        }
      ],
      items: [
        { code: 'AGG-RDX-001', name: 'RADMYX - INTEGRAL WATERPROOFING (20kg)', category: 'Aggregates', unit: 'pail', qty: 15, reorder: 25, price: 5400, cost: 4200, estSellingCost: 200, supplier: 'SUP-01' },
        { code: 'AGG-VND-001', name: 'CRYSTALLINE WATERPROOFING VANDEX 25KGS', category: 'Aggregates', unit: 'bags', qty: 45, reorder: 20, price: 3100, cost: 2500, estSellingCost: 90, supplier: 'SUP-01' },
        { code: 'AGG-SND-001', name: 'Fine Aggregates S-1 Sand', category: 'Aggregates', unit: 'm³', qty: 180, reorder: 50, price: 1200, cost: 850, estSellingCost: 50, supplier: 'SUP-03' },
        { code: 'AGG-CMN-001', name: 'Portland Cement Type 1 (40kg)', category: 'Aggregates', unit: 'bag', qty: 600, reorder: 150, price: 280, cost: 215, estSellingCost: 14, supplier: 'SUP-03' },
        { code: 'FLD-DCK-001', name: 'PU WATERPROOFING NON EXPOSED BLACK MS-300 NE-NT - DECKSEAL', category: 'Fluids', unit: 'tins', qty: 35, reorder: 20, price: 4600, cost: 4200, estSellingCost: 180, supplier: 'SUP-02' },
        { code: 'FLD-BYS-001', name: 'B-5715 BOYSEN WALLGUARD LATEX S/G WHITE (16L)', category: 'Fluids', unit: 'tins', qty: 28, reorder: 15, price: 4200, cost: 3639, estSellingCost: 120, supplier: 'SUP-03' },
        { code: 'FLD-OPT-001', name: 'OPTIMASTIC PU BLACK 1K40 20LITS', category: 'Fluids', unit: 'pails', qty: 8, reorder: 12, price: 5800, cost: 4800, estSellingCost: 250, supplier: 'SUP-02' },
        { code: 'FLD-DRY-001', name: 'DRYSEAL - INTEGRAL WATERPROOFING 8000psi 1KL/PACK', category: 'Fluids', unit: 'pack', qty: 18, reorder: 10, price: 550, cost: 450, estSellingCost: 25, supplier: 'SUP-04' },
        { code: 'SYN-BND-001', name: 'CONCRETE BONDING EPOXY A&B 3.3KGS', category: 'Synthetics', unit: 'gal/set', qty: 42, reorder: 20, price: 2100, cost: 1500, estSellingCost: 80, supplier: 'SUP-01' },
        { code: 'SYN-WST-001', name: 'RX101 - BENTONITE WATERSTOP 5M/ROLL', category: 'Synthetics', unit: 'roll', qty: 22, reorder: 15, price: 3150, cost: 2500, estSellingCost: 160, supplier: 'SUP-04' },
        { code: 'SYN-MEM-001', name: 'SBS Torch-On Waterproofing Membrane', category: 'Synthetics', unit: 'roll', qty: 65, reorder: 25, price: 4200, cost: 3350, estSellingCost: 150, supplier: 'SUP-02' },
        { code: 'SYN-MEM-002', name: 'SBS Torch On Waterproofing Membrane', category: 'Synthetics', unit: 'roll', qty: 10, reorder: 15, price: 4200, cost: 3350, estSellingCost: 150, supplier: 'SUP-02' }
      ],
      pos: [
        { id: `PO-${yy}-0001`, poNo: `${yy}-0001`, date: daysAgo(9), supplier: 'SUP-01', status: 'Received', source: 'Manual', by: 'purchasing@rvti.test',
          lines: [{ code: 'SYN-BND-001', qty: 150, received: 150 }] },
        { id: `PO-${yy}-0002`, poNo: `${yy}-0002`, date: daysAgo(2), supplier: 'SUP-02', status: 'Submitted', source: 'AI', by: 'purchasing@rvti.test',
          lines: [{ code: 'FLD-OPT-001', qty: 15, received: 0 }] }
      ],
      grns: [
        {
          id: `GRN-${yy}-0001`, grnNo: `${yy}-0001`, po: `PO-${yy}-0001`, poNo: `${yy}-0001`,
          supplier: 'SUP-01', supplierName: 'JHELET GENERAL MERCHANDISING INC.',
          date: daysAgo(6), deliveryDate: daysAgo(6), ackAt: new Date(Date.now() - 6 * 864e5).toISOString(),
          by: 'purchasing@rvti.test', siNo: 'N/A', drNo: '44609',
          checkReleasingDate: '', checkNo: '', dateOfCheck: '', remarks: 'Delivered complete in good condition',
          lines: [{
            code: 'SYN-BND-001', supplierDesc: 'EPOXY BINDER 3.3KG', buyerDesc: 'CONCRETE BONDING EPOXY A&B 3.3KGS',
            uom: 'GAL/SET', expected: 150, accepted: 150, unitCost: 1500, totalAmount: 225000, totalPurchase: 150, remainingBalance: 0
          }]
        }
      ],
      invoices: [
        {
          id: `${invPrefix}0001`, date: daysAgo(5), customer: 'WELTANCHAUNG CORPORATION',
          soldTo: { companyName: 'WELTANCHAUNG CORPORATION', address: '192 A Luna St. Brgy Poblacion Mandaluyong', contactPerson: 'NAKITA GONZAGA', contactNo: '85323782' },
          deliverTo: { address: '192 A Luna St. Brgy Poblacion Mandaluyong', contactPerson: 'CHARISMA DELLOMES', contactNo: '85323782' },
          poNo: `${yy}-0263`, drNo: `RVTI${yy}-0001`, terms: '30 DAYS', salesPerson: 'CATALINA M ALCANTARA',
          taxType: 'VATable', vatableSales: 41071.43, vatExemptSales: 0, zeroRatedSales: 0, vatAmount: 4928.57, total: 46000,
          preparedBy: 'CATALINA M. ALCANTARA', checkedBy: 'NAKITTA D. GONZAGA', approvedBy: 'ANGELA A. ANILA',
          by: 'sales@rvti.test',
          lines: [{ code: 'FLD-DCK-001', name: 'PU WATERPROOFING NON EXPOSED BLACK MS-300 NE-NT - DECKSEAL', uom: 'TINS', qty: 10, price: 4600 }]
        },
        {
          id: `${invPrefix}0002`, date: daysAgo(1), customer: 'ENGR. JONAS ALEJO',
          soldTo: { companyName: 'ENGR. JONAS ALEJO', address: 'QUEZON CITY', contactPerson: 'ENGR. JONAS ALEJO', contactNo: '+63 917 555 1234' },
          deliverTo: { address: 'QUEZON CITY', contactPerson: 'ENGR. JONAS ALEJO', contactNo: '+63 917 555 1234' },
          poNo: '', drNo: `RVTI${yy}-0002`, terms: 'DEBIT MEMO', salesPerson: 'CATALINA M ALCANTARA',
          taxType: 'VATable', vatableSales: 5625.00, vatExemptSales: 0, zeroRatedSales: 0, vatAmount: 675.00, total: 6300,
          preparedBy: 'CATALINA M. ALCANTARA', checkedBy: 'ANDREA CRUZ', approvedBy: 'ANGELA A. ANILA',
          by: 'accounting@rvti.test',
          lines: [{ code: 'SYN-WST-001', name: 'RX101 - BENTONITE WATERSTOP 5M/ROLL', uom: 'ROLL', qty: 2, price: 3150 }]
        }
      ],
      drs: [
        {
          id: `RVTI${yy}-0001`, invoiceId: `${invPrefix}0001`, date: daysAgo(5),
          clientName: 'WELTANCHAUNG CORPORATION', clientAddress: '192 A Luna St. Brgy Poblacion Mandaluyong',
          projectName: 'Mandaluyong Supply', address: '192 A Luna St. Brgy Poblacion Mandaluyong',
          project: 'Mandaluyong Supply', term: '30 DAYS', poNo: `${yy}-0263`,
          deliveredBy: 'Miguel Santos', receivedBy: 'CHARISMA DELLOMES',
          total: 46000, by: 'sales@rvti.test',
          lines: [{ code: 'FLD-DCK-001', name: 'PU WATERPROOFING NON EXPOSED BLACK MS-300 NE-NT - DECKSEAL', uom: 'TINS', qty: 10, price: 4600 }]
        },
        {
          id: `RVTI${yy}-0002`, invoiceId: `${invPrefix}0002`, date: daysAgo(1),
          clientName: 'ENGR. JONAS ALEJO', clientAddress: 'QUEZON CITY',
          projectName: '', address: '',
          project: 'ILO-ILO RESIDENCES', term: 'DEBIT MEMO', poNo: '',
          deliveredBy: 'Miguel Santos', receivedBy: '',
          total: 6300, by: 'accounting@rvti.test',
          lines: [{ code: 'SYN-WST-001', name: 'RX101 - BENTONITE WATERSTOP 5M/ROLL', uom: 'ROLL', qty: 2, price: 3150 }]
        }
      ],
      incidents: [
        {
          id: `IR-${yy}-0001`,
          controlNo: `IR-${yy}-0001`,
          date: daysAgo(3),
          what: '2 pails of RADMYX - INTEGRAL WATERPROOFING (20kg) (AGG-RDX-001) were found with dented lids and minor leakage during warehouse pallet transfer.',
          who: 'Miguel Santos (Warehousing Officer), Paolo Reyes (Head of Purchasing)',
          when: `${daysAgo(3)} at 2:15 PM`,
          where: 'RVTI Warehouse — Bay B, RM 102 WC Bldg., Mandaluyong City',
          why: 'Pallet strap shifted during forklift movement, causing the top two pails to tip against the steel rack.',
          how: 'Affected pails were immediately isolated in the quarantine area, resealed to prevent further spillage, and logged for supplier/quality inspection.',
          itemCode: 'AGG-RDX-001',
          qtyAffected: 2,
          preparedBy: 'Miguel Santos',
          receivedBy: 'Paolo Reyes',
          by: 'warehouse@rvti.test',
          createdAt: new Date(Date.now() - 3 * 864e5).toISOString()
        }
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
    customers: { async list() { return clone(db().customers || []); } },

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
        const idx = d.items.findIndex(i => i.code === code);
        const existing = idx >= 0 ? d.items[idx] : null;
        const cost = item.cost !== undefined && item.cost !== '' ? Number(item.cost) : (existing && existing.cost !== undefined ? existing.cost : Math.round(price * 0.75));
        const estSellingCost = item.estSellingCost !== undefined && item.estSellingCost !== '' ? Number(item.estSellingCost) : (existing && existing.estSellingCost !== undefined ? existing.estSellingCost : Math.round(price * 0.05));
        const rec = { code, name: item.name.trim(), category: item.category.trim(), unit: (item.unit || 'pc').trim(), qty, reorder, price, cost, estSellingCost, supplier: item.supplier };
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
        const yy = String(new Date().getFullYear()).slice(-2);
        const poNo = `${yy}-${pad(d.pos.length + 1)}`;
        const rec = {
          id: `PO-${poNo}`, poNo, date: today(), supplier: po.supplier, status: 'Submitted',
          source: po.source || 'Manual', by: user.email, lines: po.lines.map(l => ({ code: l.code, qty: Number(l.qty), received: 0 }))
        };
        d.pos.push(rec); persist(); return clone(rec);
      }
    },

    grns: {
      async list() { return clone(db().grns).sort((a, b) => b.id.localeCompare(a.id)); },
      async acknowledge({ po, deliveryDate, siNo, drNo, checkReleasingDate, checkNo, dateOfCheck, remarks, lines, discrepancyConfirmed }, user) {
        const d = db(), p = d.pos.find(x => x.id === po);
        if (!p || !['Submitted', 'Partially Received'].includes(p.status)) fail('That purchase order is not waiting for goods.');
        let mismatch = false;
        lines.forEach(l => {
          if (!Number.isInteger(l.accepted) || l.accepted < 0) fail(`Enter a whole-number accepted quantity for ${l.code}.`);
          if (l.unitCost !== undefined && (Number(l.unitCost) < 0 || isNaN(Number(l.unitCost)))) fail(`Enter a valid unit amount for ${l.code}.`);
          if (l.accepted !== l.expected) mismatch = true;
        });
        if (mismatch && !discrepancyConfirmed) fail('Quantities differ from the purchase order. Confirm the discrepancy to continue.');
        const sup = d.suppliers.find(s => s.id === p.supplier) || {};
        const enrichedLines = [];
        lines.forEach(l => {
          const pl = p.lines.find(x => x.code === l.code), it = d.items.find(i => i.code === l.code);
          const unitCost = l.unitCost !== undefined && l.unitCost !== '' ? Number(l.unitCost) : Number((it && it.cost) || 0);
          if (pl) pl.received += l.accepted;
          if (it) {
            const oldQty = Number(it.qty || 0), oldCost = Number(it.cost || 0);
            const newQty = oldQty + l.accepted;
            if (l.accepted > 0 && newQty > 0) {
              it.cost = Number((((oldQty * oldCost) + (l.accepted * unitCost)) / newQty).toFixed(4));
            }
            it.qty = newQty;
          }
          const totalPurchase = pl ? pl.qty : l.expected;
          const remainingBalance = pl ? Math.max(0, pl.qty - pl.received) : Math.max(0, l.expected - l.accepted);
          enrichedLines.push({
            code: l.code,
            supplierDesc: String(l.supplierDesc || (it && it.name) || l.code).trim(),
            buyerDesc: String(l.buyerDesc || (it && it.name) || l.code).trim(),
            uom: String(l.uom || (it && it.unit) || 'pc').toUpperCase(),
            expected: l.expected,
            accepted: l.accepted,
            unitCost,
            totalAmount: Math.round(l.accepted * unitCost * 100) / 100,
            totalPurchase,
            remainingBalance
          });
        });
        p.status = p.lines.every(l => l.received >= l.qty) ? 'Received' : 'Partially Received';
        const yy = String(new Date().getFullYear()).slice(-2);
        const seq = d.grns.length + 1;
        const grnNo = `${yy}-${pad(seq)}`;
        const rec = {
          id: `GRN-${grnNo}`,
          grnNo,
          po,
          poNo: p.poNo || String(po).replace(/^PO-/, ''),
          supplier: p.supplier,
          supplierName: sup.name || p.supplier,
          date: today(),
          deliveryDate: deliveryDate || today(),
          siNo: String(siNo || '').trim() || 'N/A',
          drNo: String(drNo || '').trim() || 'N/A',
          checkReleasingDate: checkReleasingDate || '',
          checkNo: String(checkNo || '').trim(),
          dateOfCheck: dateOfCheck || '',
          remarks: String(remarks || '').trim(),
          ackAt: nowIso(),
          by: (user && (user.name || user.email)) || 'purchasing@rvti.test',
          lines: enrichedLines
        };
        d.grns.push(rec); persist(); return clone(rec);
      },
      async update({ id, deliveryDate, siNo, drNo, checkReleasingDate, checkNo, dateOfCheck, remarks }) {
        const d = db(), g = d.grns.find(x => x.id === id);
        if (!g) fail('GRN record not found.');
        if (deliveryDate !== undefined) g.deliveryDate = deliveryDate;
        if (siNo !== undefined) g.siNo = String(siNo).trim() || 'N/A';
        if (drNo !== undefined) g.drNo = String(drNo).trim() || 'N/A';
        if (checkReleasingDate !== undefined) g.checkReleasingDate = checkReleasingDate;
        if (checkNo !== undefined) g.checkNo = String(checkNo).trim();
        if (dateOfCheck !== undefined) g.dateOfCheck = dateOfCheck;
        if (remarks !== undefined) g.remarks = String(remarks).trim();
        persist(); return clone(g);
      }
    },

    invoices: {
      async list() { return clone(db().invoices).sort((a, b) => b.id.localeCompare(a.id)); },
      async create(payload, user) {
        const d = db();
        const {
          date, customer, soldTo = {}, deliverTo = {}, poNo = '', drNo = '',
          terms = '30 DAYS', salesPerson = '', taxType = 'VATable',
          preparedBy = '', checkedBy = '', approvedBy = '', lines = []
        } = payload;
        const companyName = String(soldTo.companyName || customer || '').trim();
        if (!companyName) fail('Enter the customer / company name.');
        if (!lines.length) fail('Add at least one item.');
        const seen = new Set(), out = [];
        lines.forEach(l => {
          const it = d.items.find(i => i.code === l.code);
          if (!it) fail('Choose an item on every line.');
          if (seen.has(l.code)) fail(`${l.code} appears twice. Combine the quantities into one line.`);
          seen.add(l.code);
          const qty = Number(l.qty), price = Number(l.price);
          if (!Number.isInteger(qty) || qty < 1) fail(`Enter a whole-number quantity for ${it.name}.`);
          if (!(price >= 0) || l.price === '') fail(`Enter a price for ${it.name}.`);
          if (qty > it.qty) fail(`Only ${it.qty} ${it.unit} of ${it.name} in stock. Lower the quantity.`);
          out.push({ code: it.code, name: it.name, uom: String(it.unit || 'pc').toUpperCase(), qty, price });
        });
        out.forEach(l => { d.items.find(i => i.code === l.code).qty -= l.qty; });
        const total = Math.round(out.reduce((s, l) => s + l.qty * l.price, 0) * 100) / 100;
        let vatableSales = 0, vatExemptSales = 0, zeroRatedSales = 0, vatAmount = 0;
        if (taxType === 'VAT Exempt') vatExemptSales = total;
        else if (taxType === 'Zero Rated') zeroRatedSales = total;
        else {
          vatableSales = Math.round((total / (1 + (C.company.vatRate || 0.12))) * 100) / 100;
          vatAmount = Math.round((total - vatableSales) * 100) / 100;
        }
        const yy = String(new Date().getFullYear()).slice(-2);
        const prefix = C.invoicePrefix ? `${C.invoicePrefix}-${yy}-` : `${yy}-`;
        const n = d.invoices.filter(i => i.id.startsWith(prefix)).length + 1;
        const actorName = (user && (user.name || user.email)) || '';
        const rec = {
          id: prefix + pad(n),
          date: date || today(),
          customer: companyName,
          soldTo: {
            companyName,
            address: String(soldTo.address || '').trim(),
            contactPerson: String(soldTo.contactPerson || '').trim(),
            contactNo: String(soldTo.contactNo || '').trim()
          },
          deliverTo: {
            address: String(deliverTo.address || '').trim(),
            contactPerson: String(deliverTo.contactPerson || '').trim(),
            contactNo: String(deliverTo.contactNo || '').trim()
          },
          poNo: String(poNo || '').trim(),
          drNo: String(drNo || '').trim(),
          terms: String(terms || '').trim() || '30 DAYS',
          salesPerson: String(salesPerson || actorName).trim(),
          taxType,
          vatableSales,
          vatExemptSales,
          zeroRatedSales,
          vatAmount,
          total,
          preparedBy: String(preparedBy || salesPerson || actorName).trim(),
          checkedBy: String(checkedBy || '').trim(),
          approvedBy: String(approvedBy || '').trim(),
          by: (user && user.email) || '',
          lines: out
        };
        d.invoices.push(rec); persist(); return clone(rec);
      },
      async linkDr(invoiceId, drId) {
        const d = db(), inv = d.invoices.find(x => x.id === invoiceId);
        if (inv && !inv.drNo) { inv.drNo = drId; persist(); }
        return inv ? clone(inv) : null;
      }
    },

    drs: {
      async list() { return clone(db().drs || []).sort((a, b) => b.id.localeCompare(a.id)); },
      async create(payload, user) {
        const d = db(); d.drs = d.drs || [];
        const {
          invoiceId = '', date = '', clientName = '', clientAddress = '',
          projectName = '', address = '', project = '', term = '', poNo = '',
          deliveredBy = '', receivedBy = '', lines = []
        } = payload;
        if (!String(clientName || '').trim()) fail('Enter the client name.');
        if (!lines.length) fail('Add at least one item.');
        const out = [];
        lines.forEach(l => {
          const it = l.code ? d.items.find(i => i.code === l.code) : null;
          const desc = String(l.name || (it && it.name) || '').trim();
          if (!desc) fail('Choose or enter an item on every line.');
          const qty = Number(l.qty), price = Number(l.price);
          if (!Number.isInteger(qty) || qty < 1) fail(`Enter a whole-number quantity for ${desc}.`);
          if (!(price >= 0) || l.price === '') fail(`Enter a unit price for ${desc}.`);
          const uom = String(l.uom || (it && it.unit) || 'PCS').toUpperCase();
          out.push({ code: l.code || '', name: desc, uom, qty, price });
        });
        const yy = String(new Date().getFullYear()).slice(-2);
        const prefix = `RVTI${yy}-`;
        const n = d.drs.filter(x => x.id.startsWith(prefix)).length + 1;
        const total = Math.round(out.reduce((s, l) => s + l.qty * l.price, 0) * 100) / 100;
        const rec = {
          id: prefix + pad(n),
          invoiceId: String(invoiceId || '').trim(),
          date: date || today(),
          clientName: String(clientName).trim(),
          clientAddress: String(clientAddress || '').trim(),
          projectName: String(projectName || '').trim(),
          address: String(address || '').trim(),
          project: String(project || '').trim(),
          term: String(term || '').trim(),
          poNo: String(poNo || '').trim(),
          deliveredBy: String(deliveredBy || (user && (user.name || user.email)) || '').trim(),
          receivedBy: String(receivedBy || '').trim(),
          total,
          by: (user && user.email) || '',
          lines: out
        };
        d.drs.push(rec);
        if (rec.invoiceId) {
          const inv = d.invoices.find(x => x.id === rec.invoiceId);
          if (inv && !inv.drNo) inv.drNo = rec.id;
        }
        persist(); return clone(rec);
      }
    },

    incidents: {
      async list() { return clone(db().incidents || []).sort((a, b) => (b.controlNo || b.id).localeCompare(a.controlNo || a.id)); },
      async get(id) {
        const rec = (db().incidents || []).find(x => x.id === id || x.controlNo === id);
        return rec ? clone(rec) : null;
      },
      async create(payload, user) {
        const d = db(); d.incidents = d.incidents || [];
        const {
          controlNo = '', date = '', what = '', who = '', when = '',
          where = '', why = '', how = '', itemCode = '', qtyAffected = 0,
          preparedBy = '', receivedBy = ''
        } = payload || {};
        const reqFields = [
          ['what', 'What / Anong Nangyari'],
          ['who', 'Who / Sino ang Kasangkot'],
          ['when', 'When (Date & Time) / Kailan at Anong Oras Nangyari'],
          ['where', 'Where / Saan Nangyari'],
          ['why', 'Why / Bakit Nangyari'],
          ['how', 'How / Paano Nangyari']
        ];
        for (const [k, label] of reqFields) {
          if (!String(payload[k] || '').trim()) fail(`Complete "${label}".`);
        }
        const yy = String(new Date().getFullYear()).slice(-2);
        const prefix = `IR-${yy}-`;
        const n = d.incidents.filter(x => (x.controlNo || x.id || '').startsWith(prefix)).length + 1;
        const resolvedNo = String(controlNo || '').trim() || (prefix + pad(n));
        if (d.incidents.some(x => x.id === resolvedNo || x.controlNo === resolvedNo)) {
          fail(`Control No. ${resolvedNo} already exists.`);
        }
        const actorName = (user && (user.name || user.email)) || '';
        const rec = {
          id: resolvedNo,
          controlNo: resolvedNo,
          date: date || today(),
          what: String(what).trim(),
          who: String(who).trim(),
          when: String(when).trim(),
          where: String(where).trim(),
          why: String(why).trim(),
          how: String(how).trim(),
          itemCode: String(itemCode || '').trim(),
          qtyAffected: Number(qtyAffected) || 0,
          preparedBy: String(preparedBy || actorName).trim(),
          receivedBy: String(receivedBy || '').trim(),
          by: (user && user.email) || '',
          createdAt: nowIso()
        };
        d.incidents.push(rec);
        persist();
        return clone(rec);
      }
    },

    resetDemo() { DB = seed(); persist(); }
  };

  R.mockApi = mock;
  R.api = mock; // app.js swaps this to the Frappe adapter when config.backend === 'frappe'
  R.cache = {};
})(window.RVTI);

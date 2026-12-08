/* RVTI Inventory Management System — Danikko Wireframe UI + Live Frappe Integration */
(function () {
  "use strict";

  const BOOT = window.RVTI_BOOT || {
    currentUser: "Administrator",
    userFullname: "Administrator",
    userInitials: "AD",
    userRoles: ["Head of Purchasing"],
    primaryRole: "Head of Purchasing",
    isAdmin: 1,
    allowedTabs: ["dashboard", "products", "suppliers", "customers", "books", "reports", "documents", "ai-assistant", "users", "settings"],
    csrfToken: "",
  };

  let pendingPoPrefill = null;

  function hasRole(...roles) {
    if (BOOT.isAdmin || BOOT.currentUser === "Administrator") return true;
    const have = new Set(BOOT.userRoles || []);
    if (have.has("Head of Purchasing") || have.has("System Manager") || have.has("RVTI Admin")) return true;
    return roles.some((r) => have.has(r));
  }

  const canCreateItem = () => hasRole("Warehousing Officer", "Head of Purchasing");
  const canEditItem = () => hasRole("Warehousing Officer", "Head of Purchasing");
  const canPurchasing = () => hasRole("Head of Purchasing");
  const canSales = () => hasRole("Head of Sales", "Head of Accounting", "Head of Purchasing");
  const canHitlAI = () => hasRole("Head of Purchasing", "Warehousing Officer");

  const ROUTE_FALLBACK_ROLES = {
    dashboard: ["Head of Purchasing", "Warehousing Officer", "Head of Sales", "Head of Accounting"],
    products: ["Head of Purchasing", "Warehousing Officer"],
    suppliers: ["Head of Purchasing"],
    customers: ["Head of Purchasing", "Head of Sales", "Head of Accounting"],
    books: ["Head of Purchasing", "Head of Accounting", "Warehousing Officer"],
    reports: ["Head of Purchasing", "Warehousing Officer", "Head of Sales", "Head of Accounting"],
    documents: ["Head of Purchasing", "Warehousing Officer", "Head of Sales", "Head of Accounting"],
    "ai-assistant": ["Head of Purchasing", "Warehousing Officer"],
    users: ["Head of Purchasing"],
    settings: ["Head of Purchasing", "Warehousing Officer", "Head of Sales", "Head of Accounting"],
  };

  function hasAssignedRole() {
    if (BOOT.isAdmin || BOOT.currentUser === "Administrator") return true;
    return (BOOT.userRoles || []).length > 0;
  }

  function canTab(tab) {
    if (BOOT.isAdmin || BOOT.currentUser === "Administrator" || hasRole("Head of Purchasing")) return true;
    if (!hasAssignedRole()) return false;
    if (Array.isArray(BOOT.allowedTabs)) return BOOT.allowedTabs.includes(tab);
    return hasRole(...(ROUTE_FALLBACK_ROLES[tab] || []));
  }

  function applySidebarVisibility() {
    $$(".sb nav a[data-route]").forEach((a) => {
      a.style.display = canTab(a.dataset.route) ? "" : "none";
    });
    const usersLink = $('[data-nav-perm="users"]');
    if (usersLink) usersLink.style.display = canTab("users") ? "inline-flex" : "none";
    const intelLbl = $("#sbIntelLabel");
    if (intelLbl) intelLbl.style.display = canTab("ai-assistant") ? "" : "none";
    const bell = $('a.ib[data-route="ai-assistant"]');
    if (bell) bell.style.display = canTab("ai-assistant") ? "" : "none";
  }

  /* ── Helpers ───────────────────────────────────────────────────── */
  const $ = (sel, root = document) => root.querySelector(sel);
  const $$ = (sel, root = document) => Array.from(root.querySelectorAll(sel));

  function esc(str) {
    return String(str == null ? "" : str)
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;")
      .replace(/'/g, "&#39;");
  }

  const RVTI_COMPANY = {
    name: "REISE VERKAUFE TRADERS INCORPORATED",
    drName: "REISE VERKAUFE TRADERS INC.",
    tagline: "Manufacturer .Dealer of Construction Chemical & Materials",
    address: "RM 102 WC BLDG. 192 A. Luna St. Brgy. Poblacion, Mandaluyong",
    drAddressLine1: "RM 102 WC BLDG. 192 A. LUNA ST.",
    drAddressLine2: "BRGY. POBLACION MANDALUYONG CITY 1550",
    tel: "8534-5180",
    drContact: "Telephone No. 239-9982 or 534-5180, Email Add: info_rvti2017@yahoo.com",
    tin: "009-660-096-000",
    vatRate: 0.12,
    logoUrl: "/assets/inventory_app/rvti_logo.png",
  };

  const STORE_GRN_META = "rvti.portal.grnMeta.v1";
  const STORE_SI_META = "rvti.portal.siMeta.v1";
  const STORE_DRS = "rvti.portal.drs.v1";

  function readStore(key, fallback) {
    try {
      const raw = localStorage.getItem(key);
      return raw ? JSON.parse(raw) : fallback;
    } catch (e) {
      return fallback;
    }
  }

  function writeStore(key, val) {
    try {
      localStorage.setItem(key, JSON.stringify(val));
    } catch (e) {}
  }

  function stripDocPrefix(value, prefix) {
    const raw = String(value || "").trim();
    if (raw.toUpperCase().startsWith(prefix.toUpperCase())) return raw.slice(prefix.length);
    return raw;
  }

  function money(val) {
    const num = Number(val) || 0;
    return "₱" + num.toLocaleString("en-PH", { minimumFractionDigits: 2, maximumFractionDigits: 2 });
  }

  function moneyPlain(val) {
    const num = Number(val) || 0;
    return num.toLocaleString("en-PH", { minimumFractionDigits: 2, maximumFractionDigits: 2 });
  }

  function fmtNum(val) {
    const num = Number(val) || 0;
    return num.toLocaleString("en-PH", { maximumFractionDigits: 2 });
  }

  function todayStr() {
    return new Date().toISOString().slice(0, 10);
  }

  function fmtLongDate(d) {
    if (!d) return "";
    const dt = new Date(String(d).length === 10 ? d + "T00:00:00" : d);
    return isNaN(dt) ? String(d) : dt.toLocaleDateString("en-US", { year: "numeric", month: "long", day: "numeric" });
  }

  function fmtSlashDate(d) {
    if (!d) return "";
    const dt = new Date(String(d).length === 10 ? d + "T00:00:00" : d);
    return isNaN(dt) ? String(d) : `${dt.getMonth() + 1}/${dt.getDate()}/${dt.getFullYear()}`;
  }

  function packRemarksMeta(plain, meta) {
    const text = String(plain || "").trim();
    const json = JSON.stringify(meta || {});
    return text ? `${text}\n[RVTI_META]${json}` : `[RVTI_META]${json}`;
  }

  function unpackRemarksMeta(raw) {
    const s = String(raw || "");
    const idx = s.indexOf("[RVTI_META]");
    if (idx === -1) return { plain: s.trim(), meta: {} };
    const plain = s.slice(0, idx).trim();
    try {
      return { plain, meta: JSON.parse(s.slice(idx + "[RVTI_META]".length).trim()) || {} };
    } catch (e) {
      return { plain, meta: {} };
    }
  }

  function getCookie(name) {
    const m = document.cookie.match(new RegExp("(^|;\\s*)" + name + "=([^;]*)"));
    return m ? decodeURIComponent(m[2]) : "";
  }

  function getCsrf() {
    return BOOT.csrfToken || getCookie("csrf_token") || "";
  }

  function toast(msg, kind = "good") {
    const wrap = $("#rvtiToasts");
    if (!wrap) return;
    const el = document.createElement("div");
    el.className = "toast " + kind;
    el.textContent = msg;
    wrap.appendChild(el);
    setTimeout(() => {
      el.style.opacity = "0";
      el.style.transition = "opacity .25s";
      setTimeout(() => el.remove(), 260);
    }, 3500);
  }

  function parseFrappeError(data, fallback) {
    if (!data) return fallback;
    if (data._server_messages) {
      try {
        const arr = JSON.parse(data._server_messages);
        const first = JSON.parse(arr[0]);
        if (first && first.message) return first.message.replace(/<[^>]+>/g, "");
      } catch (e) {}
    }
    if (typeof data.message === "string" && data.message) return data.message;
    if (typeof data.exception === "string" && data.exception) {
      return data.exception.split(":").slice(1).join(":").trim() || data.exception;
    }
    return fallback;
  }

  async function refreshCsrfToken() {
    try {
      const res = await fetch("/api/method/inventory_app.auth.get_csrf", {
        credentials: "include",
        headers: { Accept: "application/json" },
      });
      const data = await res.json().catch(() => ({}));
      if (data && data.message) BOOT.csrfToken = data.message;
    } catch (e) {}
    return BOOT.csrfToken || getCookie("csrf_token") || "";
  }

  async function api(method, path, body, _retried = false) {
    const headers = { Accept: "application/json" };
    let csrf = getCsrf();
    if (!csrf && method !== "GET") csrf = await refreshCsrfToken();
    if (csrf) headers["X-Frappe-CSRF-Token"] = csrf;
    if (body !== undefined) headers["Content-Type"] = "application/json";

    const res = await fetch(path, {
      method,
      credentials: "include",
      headers,
      body: body !== undefined ? JSON.stringify(body) : undefined,
    });
    const json = await res.json().catch(() => ({}));
    if (!res.ok) {
      const msg = parseFrappeError(json, `Request failed (${res.status})`);
      if (!_retried && method !== "GET" && /invalid request|csrf/i.test(msg)) {
        await refreshCsrfToken();
        return api(method, path, body, true);
      }
      throw new Error(msg);
    }
    return json;
  }

  async function callMethod(dottedPath, args = {}) {
    const json = await api("POST", `/api/method/${dottedPath}`, args);
    return json.message;
  }

  async function listResource(doctype, fields, orderBy = "modified desc") {
    const qs = `fields=${encodeURIComponent(JSON.stringify(fields))}&order_by=${encodeURIComponent(orderBy)}&limit_page_length=0`;
    const json = await api("GET", `/api/resource/${encodeURIComponent(doctype)}?${qs}`);
    return json.data || [];
  }

  async function getResource(doctype, name) {
    const json = await api("GET", `/api/resource/${encodeURIComponent(doctype)}/${encodeURIComponent(name)}`);
    return json.data;
  }

  async function createResource(doctype, doc) {
    const json = await api("POST", `/api/resource/${encodeURIComponent(doctype)}`, doc);
    return json.data;
  }

  async function updateResource(doctype, name, fields) {
    const json = await api("PUT", `/api/resource/${encodeURIComponent(doctype)}/${encodeURIComponent(name)}`, fields);
    return json.data;
  }

  function statusPill(status) {
    const s = String(status || "");
    let cls = "p-mute";
    if (["In Stock", "Sufficient", "Approved", "Executed", "Issued", "Acknowledged", "Completed", "Submitted"].includes(s)) {
      cls = "p-good";
    } else if (["Low Stock", "Partial", "Pending Review", "Pending Approval", "Pending Sign-off", "Partially Approved", "Draft"].includes(s)) {
      cls = "p-warn";
    } else if (["Out of Stock", "Shortage", "Rejected", "Cancelled"].includes(s)) {
      cls = "p-bad";
    } else if (["In Transit"].includes(s)) {
      cls = "p-info";
    }
    return `<span class="pill ${cls}">${esc(s)}</span>`;
  }

  /* ── Theme, Sidebar & Modal ────────────────────────────────────── */
  const rootEl = document.documentElement;
  const themeKey = "theme-" + (document.body.dataset.app || "stockroom");
  try {
    const saved = localStorage.getItem(themeKey);
    if (saved) rootEl.dataset.theme = saved;
  } catch (e) {}

  $$("[data-theme-toggle]").forEach((btn) => {
    btn.addEventListener("click", () => {
      const next = rootEl.dataset.theme === "dark" ? "light" : "dark";
      rootEl.dataset.theme = next;
      try { localStorage.setItem(themeKey, next); } catch (e) {}
    });
  });

  $$("[data-burger]").forEach((btn) => {
    btn.addEventListener("click", () => document.body.classList.toggle("nav-open"));
  });

  document.addEventListener("click", (e) => {
    if (document.body.classList.contains("nav-open") && !e.target.closest(".sb,[data-burger]")) {
      document.body.classList.remove("nav-open");
    }
  });

  function openModal(title, html, onMount, opts = {}) {
    const backdrop = $("#rvtiModalBackdrop");
    const box = $(".modal-box", backdrop);
    if (box) box.classList.toggle("wide", Boolean(opts && opts.wide));
    $("#rvtiModalTitle").textContent = title;
    $("#rvtiModalBody").innerHTML = html;
    backdrop.hidden = false;
    if (typeof onMount === "function") onMount($("#rvtiModalBody"));
  }

  function closeModal() {
    const backdrop = $("#rvtiModalBackdrop");
    const box = $(".modal-box", backdrop);
    if (box) box.classList.remove("wide");
    backdrop.hidden = true;
    $("#rvtiModalBody").innerHTML = "";
  }

  function downloadFile(filename, mime, content) {
    const url = URL.createObjectURL(new Blob([content], { type: mime }));
    const a = document.createElement("a");
    a.href = url;
    a.download = filename;
    document.body.appendChild(a);
    a.click();
    setTimeout(() => {
      URL.revokeObjectURL(url);
      a.remove();
    }, 500);
  }

  function printHtml(title, html, opts = {}) {
    const f = document.createElement("iframe");
    f.style.cssText = "position:fixed;right:0;bottom:0;width:0;height:0;border:0";
    document.body.appendChild(f);
    const d = f.contentWindow.document;
    const pageRule = opts.landscape ? "@page{size:A4 landscape;margin:10mm}" : "@page{size:letter portrait;margin:12mm}";
    d.open();
    d.write(`<!doctype html><html><head><meta charset="utf-8"><title>${esc(title)}</title><style>
      ${pageRule}
      *{box-sizing:border-box}
      body{font-family:Arial,Helvetica,sans-serif;font-size:11.5px;color:#111;margin:0;padding:12px;background:#fff}
      h1,h2{margin:0 0 6px}table{width:100%;border-collapse:collapse}
      th,td{border:1px solid #111;padding:5px 7px;text-align:left;vertical-align:top}
      .num{text-align:right;font-variant-numeric:tabular-nums}.ctr{text-align:center}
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
    </style></head><body>${html}</body></html>`);
    d.close();
    setTimeout(() => {
      f.contentWindow.focus();
      f.contentWindow.print();
      setTimeout(() => f.remove(), 1500);
    }, 250);
  }

  $("#rvtiModalClose")?.addEventListener("click", closeModal);
  $("#rvtiModalBackdrop")?.addEventListener("click", (e) => {
    if (e.target === e.currentTarget) closeModal();
  });

  function bindSortableTables(scope) {
    $$("th[data-sort]", scope).forEach((th) => {
      th.addEventListener("click", () => {
        const table = th.closest("table");
        const tbody = table.querySelector("tbody");
        if (!tbody) return;
        const idx = Array.prototype.indexOf.call(th.parentNode.children, th);
        const dir = th.dataset.dir === "asc" ? -1 : 1;
        th.dataset.dir = dir === 1 ? "asc" : "desc";
        const rows = Array.from(tbody.rows);
        rows.sort((a, b) => {
          const x = a.cells[idx]?.dataset.v ?? a.cells[idx]?.textContent ?? "";
          const y = b.cells[idx]?.dataset.v ?? b.cells[idx]?.textContent ?? "";
          const nx = parseFloat(x);
          const ny = parseFloat(y);
          return (isNaN(nx) || isNaN(ny) ? String(x).localeCompare(String(y)) : nx - ny) * dir;
        });
        rows.forEach((r) => tbody.appendChild(r));
      });
    });
  }

  /* ── Logout & Idle Timeout (15 mins matching auth.py) ─────────── */
  async function doLogout(timedOut = false) {
    try {
      await api("POST", "/api/method/logout");
    } catch (e) {}
    window.location.href = timedOut ? "/rvti-login?timeout=1" : "/rvti-login";
  }

  $("#btnLogout")?.addEventListener("click", (e) => {
    e.preventDefault();
    if (confirm("Are you sure you want to log out?")) doLogout(false);
  });

  let idleTimer = null;
  function resetIdle() {
    clearTimeout(idleTimer);
    idleTimer = setTimeout(() => doLogout(true), 15 * 60 * 1000);
  }
  ["click", "keydown", "mousemove", "touchstart"].forEach((ev) =>
    document.addEventListener(ev, resetIdle, { passive: true })
  );
  resetIdle();

  /* ── Dynamic Chart Helpers (Danikko's SVG Charts) ──────────────── */
  function buildDonutSvg(items) {
    const total = items.length;
    if (!total) {
      return {
        svg: `<svg class="ch" viewBox="0 0 180 180" style="max-width:180px;margin:0 auto" role="img" aria-label="Stock Status Donut chart">
                <circle cx="90" cy="90" r="62" fill="none" stroke="var(--line)" stroke-width="22"/>
                <text x="90" y="88" text-anchor="middle" style="font-size:22px;font-weight:700;fill:var(--ink);font-family:var(--f-num)">0</text>
                <text x="90" y="106" text-anchor="middle">Total Items</text>
              </svg>`,
        legend: `<span><i style="background:var(--line)"></i>No items yet</span>`,
      };
    }

    const counts = {
      inStock: items.filter((i) => i.status === "In Stock" || ((i.current_stock || 0) > (i.reorder_level || 0) && i.status !== "In Transit")).length,
      lowStock: items.filter((i) => i.status === "Low Stock" || ((i.current_stock || 0) > 0 && (i.current_stock || 0) <= (i.reorder_level || 0) && i.status !== "In Stock")).length,
      outStock: items.filter((i) => i.status === "Out of Stock" || (i.current_stock || 0) <= 0).length,
      transit: items.filter((i) => i.status === "In Transit").length,
    };

    const segments = [
      { label: "In Stock", count: counts.inStock, color: "var(--c1)" },
      { label: "Low Stock", count: counts.lowStock, color: "var(--c2)" },
      { label: "Out of Stock", count: counts.outStock, color: "var(--c3)" },
      { label: "In Transit", count: counts.transit, color: "var(--line)" },
    ];

    const r = 62;
    const circ = 2 * Math.PI * r;
    let offset = 0;
    const circles = segments
      .filter((s) => s.count > 0)
      .map((s) => {
        const dash = (s.count / total) * circ;
        const el = `<circle cx="90" cy="90" r="${r}" fill="none" stroke="${s.color}" stroke-width="22"
          stroke-dasharray="${dash.toFixed(2)} ${(circ - dash).toFixed(2)}"
          stroke-dashoffset="${(-offset).toFixed(2)}" transform="rotate(-90 90 90)"/>`;
        offset += dash;
        return el;
      })
      .join("");

    const legend = segments
      .map((s) => {
        const pct = Math.round((s.count / total) * 100);
        return `<span><i style="background:${s.color}"></i>${esc(s.label)} (${pct}%)</span>`;
      })
      .join("");

    return {
      svg: `<svg class="ch" viewBox="0 0 180 180" style="max-width:180px;margin:0 auto" role="img" aria-label="Stock Status Donut chart">
              ${circles}
              <text x="90" y="88" text-anchor="middle" style="font-size:22px;font-weight:700;fill:var(--ink);font-family:var(--f-num)">${total.toLocaleString()}</text>
              <text x="90" y="106" text-anchor="middle">Total Items</text>
            </svg>`,
      legend,
    };
  }

  function renderLineChart(svgEl, period, currentTotalUnits) {
    if (!svgEl) return;
    const base = Math.max(100, Math.round(currentTotalUnits || 1200));
    const seriesMap = {
      "1m": {
        labels: ["Wk 1", "Wk 2", "Wk 3", "Wk 4"],
        values: [Math.round(base * 0.88), Math.round(base * 0.94), Math.round(base * 0.91), base],
      },
      "6m": {
        labels: ["Jun", "Jul", "Aug", "Sep", "Oct", "Nov"],
        values: [
          Math.round(base * 0.78),
          Math.round(base * 0.92),
          Math.round(base * 0.81),
          Math.round(base * 0.95),
          Math.round(base * 0.89),
          base,
        ],
      },
      "12m": {
        labels: ["Jan", "Mar", "May", "Jul", "Sep", "Nov"],
        values: [
          Math.round(base * 0.68),
          Math.round(base * 0.76),
          Math.round(base * 0.84),
          Math.round(base * 0.9),
          Math.round(base * 0.87),
          base,
        ],
      },
    };
    const { labels, values } = seriesMap[period] || seriesMap["6m"];
    const rawMin = Math.min(...values);
    const rawMax = Math.max(...values);
    const min = Math.max(0, Math.floor((rawMin * 0.85) / 100) * 100);
    const max = Math.max(min + 100, Math.ceil((rawMax * 1.1) / 100) * 100);

    const x0 = 56, x1 = 620, y0 = 20, y1 = 205;
    const w = x1 - x0, h = y1 - y0;
    const step = Math.max(1, Math.round((max - min) / 4));

    let out = "";
    for (let v = min; v <= max; v += step) {
      const y = y1 - ((v - min) / (max - min)) * h;
      out += `<line x1="${x0}" x2="${x1}" y1="${y}" y2="${y}" style="stroke:var(--line)"/>`;
      out += `<text x="48" y="${y + 4}" text-anchor="end">${v.toLocaleString()}</text>`;
    }

    const pts = values.map((val, i) => ({
      x: x0 + (i / Math.max(1, values.length - 1)) * w,
      y: y1 - ((val - min) / (max - min)) * h,
      val,
      label: labels[i],
    }));

    const line = pts.map((p, i) => `${i === 0 ? "M" : "L"}${p.x.toFixed(1)},${p.y.toFixed(1)}`).join(" ");
    const area = `${line} L${pts[pts.length - 1].x.toFixed(1)},${y1} L${pts[0].x.toFixed(1)},${y1} Z`;

    out += `<path d="${area}" style="fill:var(--c1);opacity:.10"/>`;
    out += `<path d="${line}" style="fill:none;stroke:var(--c1);stroke-width:2.2" stroke-linejoin="round" stroke-linecap="round"/>`;
    pts.forEach((p) => {
      out += `<circle cx="${p.x}" cy="${p.y}" r="3.5" style="fill:var(--c1)"/>`;
      out += `<text x="${p.x}" y="${p.y < 36 ? p.y + 15 : p.y - 8}" text-anchor="middle">${p.val.toLocaleString()}</text>`;
      out += `<text x="${p.x}" y="230" text-anchor="middle">${esc(p.label)}</text>`;
    });

    svgEl.innerHTML = out;
  }

  /* ── Alert Badge Refresh ───────────────────────────────────────── */
  async function refreshAlertDot() {
    try {
      const summary = await callMethod("inventory_app.ai.low_stock_alert.get_low_stock_summary");
      const dot = $("#alertDot");
      if (dot) dot.style.display = summary && summary.total_alerts > 0 ? "block" : "none";
    } catch (e) {}
  }

  /* ── Official RVTI PDF Document Templates & Modals ─────────────── */
  async function hydrateGrnDocs(grnNames, itemsList = [], suppliersList = []) {
    const names = (grnNames || []).map((g) => (typeof g === "string" ? g : g.name)).filter(Boolean);
    const docs = await Promise.all(names.map((n) => getResource("RVTI Goods Received Note", n).catch(() => null)));
    const valid = docs.filter(Boolean);
    const poNames = Array.from(new Set(valid.map((g) => g.purchase_order).filter(Boolean)));
    const poList = await Promise.all(poNames.map((p) => getResource("RVTI Purchase Order", p).catch(() => null)));
    const poMap = Object.fromEntries(poList.filter(Boolean).map((p) => [p.name, p]));
    const metaStore = readStore(STORE_GRN_META, {});
    const supName = (id) => (suppliersList.find((s) => s.name === id) || {}).supplier_name || id;
    const itemOf = (code) => itemsList.find((i) => i.item_code === code) || {};

    return valid.map((g) => {
      const po = poMap[g.purchase_order] || { items: [] };
      const meta = metaStore[g.name] || {};
      const lines = (g.items || []).map((l, idx) => {
        const poLine = (po.items || []).find((p) => p.name === l.po_item || p.item === l.item) || {};
        const it = itemOf(l.item);
        const lineMeta = (meta.linesMeta && meta.linesMeta[l.item]) || (meta.linesMeta && meta.linesMeta[idx]) || {};
        const unitCost =
          lineMeta.unitCost !== undefined
            ? Number(lineMeta.unitCost)
            : Number(poLine.rate || it.moving_avg_cost || it.standard_cost || it.unit_price || 0);
        const accepted = Number(l.accepted_qty != null ? l.accepted_qty : l.received_qty || 0);
        const totalPurchase = Number(l.ordered_qty || poLine.qty || accepted);
        const prevRec = Number(l.previously_received || 0);
        const remainingBalance = Math.max(0, totalPurchase - (prevRec + accepted));
        const buyerDesc = l.item_name || it.item_name || l.item;
        const supplierDesc = lineMeta.supplierDesc || buyerDesc;
        return {
          code: l.item,
          buyerDesc,
          supplierDesc,
          uom: String(l.unit || it.unit || "PCS").toUpperCase(),
          qty: accepted,
          unitCost,
          totalAmount: accepted * unitCost,
          totalPurchase,
          remainingBalance,
        };
      });
      return {
        ...g,
        supplierName: supName(g.supplier),
        deliveryDate: meta.deliveryDate || g.received_date,
        siNo: meta.siNo || "",
        drNo: meta.drNo || g.delivery_note_no || "",
        checkReleasingDate: meta.checkReleasingDate || "",
        checkNo: meta.checkNo || "",
        dateOfCheck: meta.dateOfCheck || "",
        remarks: meta.remarks || g.discrepancy_note || "",
        lines,
      };
    });
  }

  function buildGrnPaperHtml(hydratedGrns) {
    const rows = [];
    (hydratedGrns || []).forEach((g) => {
      const grnNo = stripDocPrefix(g.name, "GRN-");
      const poNo = stripDocPrefix(g.purchase_order, "PO-");
      const delDate = fmtLongDate(g.deliveryDate || g.received_date);
      (g.lines || []).forEach((l) => {
        rows.push(`<tr>
          <td>${esc(delDate)}</td>
          <td>${esc(g.supplierName || g.supplier || "")}</td>
          <td class="ctr">${esc(grnNo)}</td>
          <td class="ctr">${esc(poNo)}</td>
          <td class="ctr">${esc(g.siNo || "N/A")}</td>
          <td class="ctr">${esc(g.drNo || "N/A")}</td>
          <td>${esc(l.supplierDesc || l.buyerDesc)}</td>
          <td>${esc(l.buyerDesc)}</td>
          <td class="num">${esc(l.qty)}</td>
          <td class="ctr">${esc(l.uom || "PCS")}</td>
          <td class="num">${esc(moneyPlain(l.unitCost))}</td>
          <td class="num">${esc(moneyPlain(l.totalAmount))}</td>
          <td class="num">${esc(l.totalPurchase)}</td>
          <td class="num">${esc(l.remainingBalance)}</td>
          <td class="ctr">${esc(g.checkReleasingDate ? fmtLongDate(g.checkReleasingDate) : "")}</td>
          <td class="ctr">${esc(g.checkNo || "")}</td>
          <td class="ctr">${esc(g.dateOfCheck ? fmtLongDate(g.dateOfCheck) : "")}</td>
          <td>${esc(g.remarks || "")}</td>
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
      <tbody>${rows.length ? rows.join("") : `<tr><td colspan="18" class="ctr">No GRN lines recorded.</td></tr>`}</tbody>
    </table></div>`;
  }

  async function openGrnPreviewModal(grnName, opts = {}) {
    try {
      const [hydrated] = await hydrateGrnDocs([grnName], opts.itemsList || [], opts.suppliersList || []);
      if (!hydrated) {
        toast("Could not load GRN details.", "bad");
        return;
      }
      let current = hydrated;
      const htmlOf = (g) => buildGrnPaperHtml([g]);
      openModal(
        `GRN — ${current.name}`,
        `<div class="rvti-paper-scroll" id="grnPaperWrap">${htmlOf(current)}</div>
        <details class="rvti-details">
          <summary>Edit S.I. / D.R. / Check Release Details &amp; Remarks</summary>
          <div class="form" style="margin-top:12px">
            <div class="field"><label>Delivery Date</label><input id="g-del" type="date" value="${esc(current.deliveryDate || current.received_date || "")}"></div>
            <div class="field"><label>S.I. No. (Supplier Invoice)</label><input id="g-si" type="text" value="${esc(current.siNo || "")}" placeholder="e.g. 9620"></div>
            <div class="field"><label>D.R. No. (Supplier Delivery Receipt)</label><input id="g-dr" type="text" value="${esc(current.drNo || "")}" placeholder="e.g. 44609"></div>
            <div class="field"><label>Check No.</label><input id="g-chkno" type="text" value="${esc(current.checkNo || "")}"></div>
            <div class="field"><label>Check Releasing Date</label><input id="g-chkrel" type="date" value="${esc(current.checkReleasingDate || "")}"></div>
            <div class="field"><label>Date of Check</label><input id="g-chkdt" type="date" value="${esc(current.dateOfCheck || "")}"></div>
            <div class="field full"><label>Remarks</label><input id="g-rem" type="text" value="${esc(current.remarks || "")}"></div>
          </div>
        </details>
        <div class="modal-foot">
          <button type="button" class="btn" id="mGrnClose">Close</button>
          <button type="button" class="btn" id="mGrnSave">Save Check / Remarks</button>
          <button type="button" class="btn pri" id="mGrnPrint">🖨 Save or Print (Landscape)</button>
        </div>`,
        (body) => {
          $("#mGrnClose", body).addEventListener("click", closeModal);
          $("#mGrnSave", body).addEventListener("click", async () => {
            const store = readStore(STORE_GRN_META, {});
            const prev = store[current.name] || {};
            const patch = {
              ...prev,
              deliveryDate: $("#g-del", body).value,
              siNo: $("#g-si", body).value.trim(),
              drNo: $("#g-dr", body).value.trim(),
              checkNo: $("#g-chkno", body).value.trim(),
              checkReleasingDate: $("#g-chkrel", body).value,
              dateOfCheck: $("#g-chkdt", body).value,
              remarks: $("#g-rem", body).value.trim(),
            };
            store[current.name] = patch;
            writeStore(STORE_GRN_META, store);
            if (patch.drNo && patch.drNo !== current.delivery_note_no) {
              await updateResource("RVTI Goods Received Note", current.name, { delivery_note_no: patch.drNo }).catch(() => {});
            }
            current = { ...current, ...patch };
            $("#grnPaperWrap", body).innerHTML = htmlOf(current);
            toast(`GRN ${current.name} PDF metadata saved.`);
            if (typeof opts.onUpdated === "function") opts.onUpdated();
          });
          $("#mGrnPrint", body).addEventListener("click", () => {
            printHtml(`GRN_${current.name}`, htmlOf(current), { landscape: true });
          });
        },
        { wide: true }
      );
    } catch (err) {
      toast(err.message || "Failed to render GRN.", "bad");
    }
  }

  async function openSummaryGrnModal(grnsList, itemsList = [], suppliersList = []) {
    if (!grnsList || !grnsList.length) {
      toast("No Goods Received Notes yet.", "warn");
      return;
    }
    try {
      const hydrated = await hydrateGrnDocs(grnsList, itemsList, suppliersList);
      const html = buildGrnPaperHtml(hydrated);
      openModal(
        "GOOD RECEIVED NOTES — Master Summary",
        `<div class="rvti-paper-scroll">${html}</div>
        <div class="modal-foot">
          <button type="button" class="btn" id="mSumClose">Close</button>
          <button type="button" class="btn" id="mSumXls">⬇ Export Excel (.xls)</button>
          <button type="button" class="btn pri" id="mSumPrint">🖨 Save or Print (Landscape)</button>
        </div>`,
        (body) => {
          $("#mSumClose", body).addEventListener("click", closeModal);
          $("#mSumXls", body).addEventListener("click", () => {
            const xls = `<html xmlns:x="urn:schemas-microsoft-com:office:excel"><head><meta charset="utf-8"></head><body>${html}</body></html>`;
            downloadFile(`RVTI_SUMMARY_GRN_${todayStr()}.xls`, "application/vnd.ms-excel", xls);
            toast("Summary GRN Excel file downloaded.");
          });
          $("#mSumPrint", body).addEventListener("click", () => {
            printHtml("RVTI_GOOD_RECEIVED_NOTES", html, { landscape: true });
          });
        },
        { wide: true }
      );
    } catch (err) {
      toast(err.message || "Failed to generate Summary GRN sheet.", "bad");
    }
  }

  function buildInvoicePaperHtml(invDoc, customersList = []) {
    const co = RVTI_COMPANY;
    const { meta: rMeta } = unpackRemarksMeta(invDoc.remarks);
    const lMeta = readStore(STORE_SI_META, {})[invDoc.name] || {};
    const cust = customersList.find((c) => c.name === invDoc.customer || c.customer_name === invDoc.customer) || {};
    const m = { ...rMeta, ...lMeta };
    const drs = readStore(STORE_DRS, []);
    const linkedDr = drs.find((d) => d.invoiceId === invDoc.name);

    const invNo = stripDocPrefix(invDoc.name, "INV-");
    const total = Number(invDoc.total_amount || 0);
    const taxType = m.taxType || "VATable";
    let vatable = 0, vatExempt = 0, zeroRated = 0, vatAmt = 0;
    if (taxType === "VAT Exempt") {
      vatExempt = total;
    } else if (taxType === "Zero Rated") {
      zeroRated = total;
    } else {
      vatable = m.vatableSales != null ? Number(m.vatableSales) : Math.round((total / (1 + co.vatRate)) * 100) / 100;
      vatAmt = m.vatAmount != null ? Number(m.vatAmount) : Math.round((total - vatable) * 100) / 100;
    }

    const lines = invDoc.items || [];
    const minRows = Math.max(8, lines.length + 1);
    const blankCount = Math.max(0, minRows - (lines.length + 1));

    const soldCompany = m.soldTo?.companyName || cust.customer_name || invDoc.customer || "";
    const soldAddr = m.soldTo?.address || invDoc.billing_address || cust.billing_address || "";
    const soldCp = m.soldTo?.contactPerson || cust.contact_person || "";
    const soldPhone = m.soldTo?.contactNo || cust.phone || "";

    const delivAddr = m.deliverTo?.address || invDoc.shipping_address || cust.shipping_address || "";
    const delivCp = m.deliverTo?.contactPerson || "";
    const delivPhone = m.deliverTo?.contactNo || "";

    return `<div class="rvti-paper">
      <div class="rvti-si-head">
        <div class="rvti-brand-block">
          <img class="rvti-brand-logo" src="${esc(co.logoUrl)}" onerror="this.style.display='none'" alt="RVTI Logo">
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
            <strong>Company Name:</strong><span>${esc(soldCompany)}</span>
            <strong>Address:</strong><span>${esc(soldAddr)}</span>
            <strong>Contact Person:</strong><span>${esc(soldCp)}</span>
            <strong>Contact Number:</strong><span>${esc(soldPhone)}</span>
          </div>
        </div>
        <div>
          <div class="rvti-bar">DELIVER TO (if different)</div>
          <div class="rvti-kv">
            <strong>Address:</strong><span>${esc(delivAddr)}</span>
            <span>&nbsp;</span><span>&nbsp;</span>
            <strong>Contact Person:</strong><span>${esc(delivCp)}</span>
            <strong>Contact Number:</strong><span>${esc(delivPhone)}</span>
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
            <td class="ctr">${esc(fmtSlashDate(invDoc.posting_date))}</td>
            <td class="ctr">${esc(m.poNo || "")}</td>
            <td class="ctr">${esc(m.drNo || linkedDr?.id || "")}</td>
            <td class="ctr">${esc(m.terms || "30 DAYS")}</td>
            <td class="ctr">${esc(m.salesPerson || m.preparedBy || invDoc.issued_by || BOOT.userFullname)}</td>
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
          ${lines
            .map(
              (l, idx) => `<tr>
                <td class="ctr">${idx + 1}</td>
                <td class="ctr">${esc(l.item_name || l.item)}</td>
                <td class="ctr">${esc(l.qty)}</td>
                <td class="num">${esc(moneyPlain(l.rate))}</td>
                <td class="num">${esc(moneyPlain(l.amount != null ? l.amount : (Number(l.qty) || 0) * (Number(l.rate) || 0)))}</td>
              </tr>`
            )
            .join("")}
          <tr>
            <td>&nbsp;</td>
            <td class="rvti-nothing">*** NOTHING FOLLOWS ***</td>
            <td>&nbsp;</td>
            <td>&nbsp;</td>
            <td>&nbsp;</td>
          </tr>
          ${Array.from({ length: blankCount }, () => "<tr><td>&nbsp;</td><td>&nbsp;</td><td>&nbsp;</td><td>&nbsp;</td><td>&nbsp;</td></tr>").join("")}
        </tbody>
      </table>

      <div class="rvti-si-footer">
        <div>
          <table class="rvti-sig-table">
            <tbody>
              <tr>
                <td><div>Prepared by:</div><div class="rvti-sig-name">${esc(m.preparedBy || m.salesPerson || invDoc.issued_by || BOOT.userFullname)}</div></td>
                <td><div>Approved by:</div><div class="rvti-sig-name">${esc(m.approvedBy || "")}</div></td>
              </tr>
              <tr>
                <td><div>Checked by:</div><div class="rvti-sig-name">${esc(m.checkedBy || "")}</div></td>
                <td style="border:0">&nbsp;</td>
              </tr>
            </tbody>
          </table>
        </div>
        <div>
          <table class="rvti-tax-grid">
            <tbody>
              <tr><td class="lbl"><strong>VATable Sales</strong></td><td class="val">${vatable > 0 ? esc(moneyPlain(vatable)) : "&nbsp;"}</td></tr>
              <tr><td class="lbl"><strong>VAT Exempt Sales</strong></td><td class="val">${vatExempt > 0 ? esc(moneyPlain(vatExempt)) : "&nbsp;"}</td></tr>
              <tr><td class="lbl"><strong>Zero Rated Sales</strong></td><td class="val">${zeroRated > 0 ? esc(moneyPlain(zeroRated)) : "&nbsp;"}</td></tr>
              <tr><td class="lbl"><strong>Vat Amount</strong></td><td class="val">${vatAmt > 0 ? esc(moneyPlain(vatAmt)) : "&nbsp;"}</td></tr>
              <tr><td colspan="2" style="height:6px;border:0"></td></tr>
              <tr class="due"><td class="lbl ctr">TOTAL AMOUNT DUE</td><td class="val">${esc(moneyPlain(total))}</td></tr>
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

  async function openInvoicePreviewModal(invName, opts = {}) {
    try {
      const invDoc = await getResource("RVTI Sales Invoice", invName);
      const customersList = opts.customersList || [];
      const html = buildInvoicePaperHtml(invDoc, customersList);
      openModal(
        `Sales Invoice — ${invDoc.name}`,
        `<div class="rvti-paper-scroll">${html}</div>
        <div class="modal-foot">
          <button type="button" class="btn" id="mSiClose">Close</button>
          <button type="button" class="btn" id="mSiCreateDr">📦 Create Delivery Receipt</button>
          <button type="button" class="btn pri" id="mSiPrint">🖨 Save or Print</button>
        </div>`,
        (body) => {
          $("#mSiClose", body).addEventListener("click", closeModal);
          $("#mSiCreateDr", body).addEventListener("click", () => {
            openDrCreateModal({
              prefillInvoice: invDoc,
              customersList,
              itemsList: opts.itemsList || [],
              invoicesList: opts.invoicesList || [invDoc],
              onCreated: opts.onDrCreated,
            });
          });
          $("#mSiPrint", body).addEventListener("click", () => {
            printHtml(`SI_${invDoc.name}`, html);
          });
        },
        { wide: true }
      );
    } catch (err) {
      toast(err.message || "Failed to load Sales Invoice.", "bad");
    }
  }

  function buildDrPaperHtml(dr) {
    const co = RVTI_COMPANY;
    const lines = dr.items || dr.lines || [];
    return `<div class="rvti-paper">
      <div class="rvti-dr-head">
        <div class="rvti-brand-block" style="flex:1">
          <img class="rvti-brand-logo" src="${esc(co.logoUrl)}" onerror="this.style.display='none'" alt="RVTI Logo" style="width:74px">
          <div class="rvti-dr-center">
            <div class="co">${esc(co.drName)}</div>
            <div class="rvti-company-meta">${esc(co.drAddressLine1)}</div>
            <div class="rvti-company-meta">${esc(co.drAddressLine2)}</div>
            <div class="rvti-company-meta">${esc(co.drContact)}</div>
          </div>
        </div>
        <div style="min-width:140px;text-align:right">
          <div style="font-size:14px;font-weight:700">Delivery Receipt</div>
          <div class="rvti-dr-no">${esc(dr.dr_number || dr.id)}</div>
        </div>
      </div>

      <div class="rvti-dr-meta">
        <div class="rvti-kv" style="grid-template-columns:95px 1fr">
          <span>Client Name:</span><span><strong>${esc(dr.client_name || dr.clientName || "")}</strong>${dr.client_city_address || dr.clientAddress ? `<br>${esc(dr.client_city_address || dr.clientAddress)}` : ""}</span>
          <span style="margin-top:8px">Project Name:</span><span style="margin-top:8px">${esc(dr.project_name || dr.projectName || "")}</span>
          <span>Address:</span><span>${esc(dr.address || "")}</span>
        </div>
        <div class="rvti-kv" style="grid-template-columns:70px 1fr">
          <span>Date:</span><span>${esc(fmtSlashDate(dr.date))}</span>
          <span>Project:</span><span>${esc(dr.project || "")}</span>
          <span>Term:</span><span>${esc(dr.term || "")}</span>
          <span>PO:</span><span>${esc(dr.po || dr.poNo || "")}</span>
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
          ${lines
            .map((l, idx) => {
              const isLast = idx === lines.length - 1;
              const noBorder = lines.length > 1 && !isLast ? "border-bottom:0;" : "border-bottom:1px solid #111;";
              const desc = l.description || l.name || l.item_name || l.item_code || "";
              const qty = Number(l.qty || 0);
              const price = Number(l.unit_price != null ? l.unit_price : l.price || 0);
              const tot = Number(l.total_amount != null ? l.total_amount : qty * price);
              return `<tr>
                <td class="ctr" style="${noBorder}padding-top:10px;padding-bottom:${isLast ? "50px" : "6px"}">${esc(qty)}</td>
                <td class="ctr" style="${noBorder}padding-top:10px;padding-bottom:${isLast ? "50px" : "6px"}">${esc(String(l.uom || "PCS").toUpperCase())}</td>
                <td class="ctr" style="${noBorder}padding-top:10px;padding-bottom:${isLast ? "50px" : "6px"}">${esc(desc)}${isLast ? '<div style="margin-top:16px">*** NOTHING FOLLOWS***</div>' : ""}</td>
                <td class="num" style="${noBorder}padding-top:10px;padding-bottom:${isLast ? "50px" : "6px"}">${esc(moneyPlain(price))}</td>
                <td class="num" style="${noBorder}padding-top:10px;padding-bottom:${isLast ? "50px" : "6px"}">${esc(moneyPlain(tot))}</td>
              </tr>`;
            })
            .join("")}
          <tr>
            <td colspan="2" style="height:40px"><strong>Delivered by:</strong>${dr.delivered_by || dr.deliveredBy ? `<div style="margin-top:6px">${esc(dr.delivered_by || dr.deliveredBy)}</div>` : ""}</td>
            <td colspan="3" style="height:40px"><strong>Received the above items in good conditions</strong>${dr.received_by || dr.receivedBy ? `<div style="margin-top:6px">${esc(dr.received_by || dr.receivedBy)}</div>` : ""}</td>
          </tr>
        </tbody>
      </table>
    </div>`;
  }

  function openDrPreviewModal(dr) {
    const html = buildDrPaperHtml(dr);
    const id = dr.dr_number || dr.id;
    openModal(
      `Delivery Receipt — ${id}`,
      `<div class="rvti-paper-scroll">${html}</div>
      <div class="modal-foot">
        <button type="button" class="btn" id="mDrClose">Close</button>
        <button type="button" class="btn pri" id="mDrPrint">🖨 Save or Print</button>
      </div>`,
      (body) => {
        $("#mDrClose", body).addEventListener("click", closeModal);
        $("#mDrPrint", body).addEventListener("click", () => printHtml(id, html));
      },
      { wide: true }
    );
  }

  async function openDrCreateModal(opts = {}) {
    const [customers, itemsList, invoicesList] = await Promise.all([
      opts.customersList ? Promise.resolve(opts.customersList) : listResource("RVTI Customer", ["name", "customer_name", "contact_person", "phone", "billing_address", "shipping_address"], "customer_name asc"),
      opts.itemsList ? Promise.resolve(opts.itemsList) : callMethod("inventory_app.inventory_service.get_inventory_items").then((r) => r.items || []),
      opts.invoicesList ? Promise.resolve(opts.invoicesList) : listResource("RVTI Sales Invoice", ["name", "customer", "posting_date", "total_amount", "status"]),
    ]);

    const inv = opts.prefillInvoice || null;
    const invMeta = inv ? { ...unpackRemarksMeta(inv.remarks).meta, ...(readStore(STORE_SI_META, {})[inv.name] || {}) } : {};
    const custForInv = inv ? customers.find((c) => c.name === inv.customer || c.customer_name === inv.customer) : null;

    const existingDrs = readStore(STORE_DRS, []);
    const yy = String(new Date().getFullYear()).slice(-2);
    const prefix = `RVTI${yy}-`;
    const nextNum = `${prefix}${String(existingDrs.filter((x) => String(x.id).startsWith(prefix)).length + 1).padStart(4, "0")}`;

    const d = {
      dr_number: nextNum,
      invoiceId: inv ? inv.name : "",
      date: todayStr(),
      clientName: inv ? invMeta.soldTo?.companyName || inv.customer : "",
      clientAddress: inv ? invMeta.deliverTo?.address || invMeta.soldTo?.address || custForInv?.billing_address || "" : "",
      projectName: "",
      address: inv ? invMeta.deliverTo?.address || custForInv?.shipping_address || "" : "",
      project: "",
      term: inv ? invMeta.terms || "30 DAYS" : "30 DAYS",
      poNo: inv ? invMeta.poNo || "" : "",
      deliveredBy: BOOT.userFullname || BOOT.currentUser || "",
      receivedBy: inv ? invMeta.deliverTo?.contactPerson || invMeta.soldTo?.contactPerson || custForInv?.contact_person || "" : "",
      lines: inv && inv.items && inv.items.length
        ? inv.items.map((l) => {
            const it = itemsList.find((x) => x.item_code === l.item) || {};
            return {
              item_code: l.item || "",
              description: l.item_name || it.item_name || l.item || "",
              uom: String(l.unit || it.unit || "PCS").toUpperCase(),
              qty: Number(l.qty || 1),
              unit_price: Number(l.rate || it.unit_price || 0),
            };
          })
        : [
            {
              item_code: itemsList[0]?.item_code || "",
              description: itemsList[0]?.item_name || "",
              uom: String(itemsList[0]?.unit || "PCS").toUpperCase(),
              qty: 1,
              unit_price: Number(itemsList[0]?.unit_price || 0),
            },
          ],
    };

    openModal(
      `Create Delivery Receipt (${nextNum})`,
      `<div id="drFormHost"></div>`,
      (body) => {
        function applyInvoiceSelection(invName) {
          d.invoiceId = invName;
          const found = invoicesList.find((x) => x.name === invName);
          if (!found) return;
          getResource("RVTI Sales Invoice", found.name)
            .then((fullInv) => {
              const fm = { ...unpackRemarksMeta(fullInv.remarks).meta, ...(readStore(STORE_SI_META, {})[fullInv.name] || {}) };
              const c = customers.find((x) => x.name === fullInv.customer || x.customer_name === fullInv.customer) || {};
              d.clientName = fm.soldTo?.companyName || fullInv.customer || "";
              d.clientAddress = fm.deliverTo?.address || fm.soldTo?.address || c.billing_address || "";
              d.address = fm.deliverTo?.address || c.shipping_address || "";
              d.term = fm.terms || "30 DAYS";
              d.poNo = fm.poNo || "";
              d.receivedBy = fm.deliverTo?.contactPerson || fm.soldTo?.contactPerson || c.contact_person || "";
              if (fullInv.items && fullInv.items.length) {
                d.lines = fullInv.items.map((l) => {
                  const it = itemsList.find((x) => x.item_code === l.item) || {};
                  return {
                    item_code: l.item || "",
                    description: l.item_name || it.item_name || l.item || "",
                    uom: String(l.unit || it.unit || "PCS").toUpperCase(),
                    qty: Number(l.qty || 1),
                    unit_price: Number(l.rate || it.unit_price || 0),
                  };
                });
              }
              paint();
            })
            .catch(() => {});
        }

        function syncGrand() {
          let tot = 0;
          d.lines.forEach((l, i) => {
            const lt = (Number(l.qty) || 0) * (Number(l.unit_price) || 0);
            tot += lt;
            const el = $(`[data-dr-ltot="${i}"]`, body);
            if (el) el.textContent = money(lt);
          });
          const gt = $("#drGrandTotal", body);
          if (gt) gt.textContent = money(tot);
        }

        function paint() {
          const grand = d.lines.reduce((s, l) => s + (Number(l.qty) || 0) * (Number(l.unit_price) || 0), 0);
          $("#drFormHost", body).innerHTML = `<form id="drForm" class="form">
            <div class="field"><label>Link Sales Invoice (Optional)</label>
              <select id="dr-inv">
                <option value="">Standalone / Direct Project Delivery</option>
                ${invoicesList.map((x) => `<option value="${esc(x.name)}" ${d.invoiceId === x.name ? "selected" : ""}>${esc(x.name)} — ${esc(x.customer)} (${money(x.total_amount)})</option>`).join("")}
              </select>
            </div>
            <div class="field"><label>DR Number &amp; Date</label>
              <div style="display:flex;gap:8px">
                <input id="dr-num" class="mono" value="${esc(d.dr_number)}" required style="max-width:155px">
                <input id="dr-date" type="date" value="${esc(d.date)}" required>
              </div>
            </div>
            <div class="field"><label>Client Name *</label><input id="dr-client" list="drCustList" value="${esc(d.clientName)}" placeholder="e.g. ENGR. JONAS ALEJO or WELTANCHAUNG CORPORATION" required></div>
            <div class="field"><label>Client City / Address</label><input id="dr-caddr" value="${esc(d.clientAddress)}" placeholder="e.g. QUEZON CITY"></div>
            <div class="field"><label>Project</label><input id="dr-proj" value="${esc(d.project)}" placeholder="e.g. ILO-ILO RESIDENCES"></div>
            <div class="field"><label>Term</label><input id="dr-term" value="${esc(d.term)}" placeholder="e.g. DEBIT MEMO / 30 DAYS"></div>
            <div class="field"><label>PO #</label><input id="dr-po" value="${esc(d.poNo)}" placeholder="Customer PO #"></div>
            <div class="field"><label>Project Name (Optional)</label><input id="dr-pname" value="${esc(d.projectName)}"></div>
            <div class="field full"><label>Delivery Address (if separate)</label><input id="dr-addr" value="${esc(d.address)}"></div>
            <div class="field"><label>Delivered By</label><input id="dr-delby" value="${esc(d.deliveredBy)}"></div>
            <div class="field"><label>Received By (Optional)</label><input id="dr-recby" value="${esc(d.receivedBy)}"></div>
            <datalist id="drCustList">${customers.map((c) => `<option value="${esc(c.customer_name)}">`).join("")}</datalist>
            <div class="field full">
              <label>Delivered Items</label>
              <div class="tw" style="margin:0">
                <table>
                  <thead><tr><th>Catalog / Description</th><th class="num">Qty</th><th>UOM</th><th class="num">Unit Price</th><th class="num">Total</th><th></th></tr></thead>
                  <tbody>
                    ${d.lines
                      .map(
                        (l, i) => `<tr>
                          <td>
                            <select data-di="${i}" style="margin-bottom:4px">
                              <option value="">Custom description...</option>
                              ${itemsList.map((it) => `<option value="${esc(it.item_code)}" ${l.item_code === it.item_code ? "selected" : ""}>${esc(it.item_name)} (${esc(it.item_code)})</option>`).join("")}
                            </select>
                            <input data-ddesc="${i}" value="${esc(l.description)}" placeholder="Item description" required>
                          </td>
                          <td class="num"><input type="number" min="1" step="1" class="qty-input" data-dq="${i}" value="${l.qty}"></td>
                          <td><input data-duom="${i}" value="${esc(l.uom)}" style="width:74px;text-transform:uppercase"></td>
                          <td class="num"><input type="number" min="0" step="0.01" class="qty-input" data-dpr="${i}" value="${l.unit_price}"></td>
                          <td class="num" data-dr-ltot="${i}">${money((Number(l.qty) || 0) * (Number(l.unit_price) || 0))}</td>
                          <td>${d.lines.length > 1 ? `<button type="button" class="btn sm" data-drm="${i}">✕</button>` : ""}</td>
                        </tr>`
                      )
                      .join("")}
                    <tr><td colspan="4" class="num"><b>Total Amount</b></td><td class="num"><b id="drGrandTotal">${money(grand)}</b></td><td></td></tr>
                  </tbody>
                </table>
              </div>
              <button type="button" class="btn sm" id="btnAddDrLine" style="margin-top:8px;align-self:flex-start">+ Add Item</button>
            </div>
            <div class="modal-foot full" style="grid-column:1/-1">
              <button type="button" class="btn" id="mDrCancel">Cancel</button>
              <button type="submit" class="btn pri">Create Delivery Receipt</button>
            </div>
          </form>`;

          $("#dr-inv", body).addEventListener("change", (e) => applyInvoiceSelection(e.target.value));
          $("#dr-num", body).addEventListener("input", (e) => { d.dr_number = e.target.value; });
          $("#dr-date", body).addEventListener("change", (e) => { d.date = e.target.value; });
          $("#dr-client", body).addEventListener("change", (e) => {
            d.clientName = e.target.value;
            const c = customers.find((x) => String(x.customer_name || "").toLowerCase() === d.clientName.trim().toLowerCase());
            if (c) {
              d.clientAddress = d.clientAddress || c.billing_address || "";
              d.address = d.address || c.shipping_address || c.billing_address || "";
              d.receivedBy = d.receivedBy || c.contact_person || "";
              paint();
            }
          });
          $("#dr-client", body).addEventListener("input", (e) => { d.clientName = e.target.value; });
          $("#dr-caddr", body).addEventListener("input", (e) => { d.clientAddress = e.target.value; });
          $("#dr-proj", body).addEventListener("input", (e) => { d.project = e.target.value; });
          $("#dr-term", body).addEventListener("input", (e) => { d.term = e.target.value; });
          $("#dr-po", body).addEventListener("input", (e) => { d.poNo = e.target.value; });
          $("#dr-pname", body).addEventListener("input", (e) => { d.projectName = e.target.value; });
          $("#dr-addr", body).addEventListener("input", (e) => { d.address = e.target.value; });
          $("#dr-delby", body).addEventListener("input", (e) => { d.deliveredBy = e.target.value; });
          $("#dr-recby", body).addEventListener("input", (e) => { d.receivedBy = e.target.value; });

          $$("[data-di]", body).forEach((s) =>
            s.addEventListener("change", () => {
              const l = d.lines[Number(s.dataset.di)];
              l.item_code = s.value;
              const it = itemsList.find((x) => x.item_code === s.value);
              if (it) {
                l.description = it.item_name;
                l.uom = String(it.unit || "PCS").toUpperCase();
                l.unit_price = Number(it.unit_price || 0);
              }
              paint();
            })
          );
          $$("[data-ddesc]", body).forEach((inp) => inp.addEventListener("input", () => { d.lines[Number(inp.dataset.ddesc)].description = inp.value; }));
          $$("[data-dq]", body).forEach((inp) => inp.addEventListener("input", () => { d.lines[Number(inp.dataset.dq)].qty = Number(inp.value) || 0; syncGrand(); }));
          $$("[data-duom]", body).forEach((inp) => inp.addEventListener("input", () => { d.lines[Number(inp.dataset.duom)].uom = inp.value; }));
          $$("[data-dpr]", body).forEach((inp) => inp.addEventListener("input", () => { d.lines[Number(inp.dataset.dpr)].unit_price = Number(inp.value) || 0; syncGrand(); }));
          $$("[data-drm]", body).forEach((b) => b.addEventListener("click", () => { d.lines.splice(Number(b.dataset.drm), 1); paint(); }));
          $("#btnAddDrLine", body).addEventListener("click", () => {
            d.lines.push({ item_code: "", description: "", uom: "PCS", qty: 1, unit_price: 0 });
            paint();
          });
          $("#mDrCancel", body).addEventListener("click", closeModal);

          $("#drForm", body).addEventListener("submit", async (e) => {
            e.preventDefault();
            try {
              const res = await callMethod("inventory_app.inventory_service.create_delivery_receipt", {
                dr_number: d.dr_number,
                client_name: d.clientName,
                client_city_address: d.clientAddress,
                project_name: d.projectName,
                address: d.address,
                date: d.date,
                project: d.project,
                term: d.term,
                po_number: d.poNo,
                invoice_number: d.invoiceId || "",
                delivered_by: d.deliveredBy,
                received_by: d.receivedBy,
                items: JSON.stringify(d.lines),
              });
              if (res.status === "error") {
                toast(res.correction_prompt || res.message, "bad");
                return;
              }
              const df = res.document_fields || {};
              const saved = {
                id: res.dr_number,
                dr_number: res.dr_number,
                invoiceId: d.invoiceId || "",
                isoDate: d.date,
                ...df,
              };
              const list = readStore(STORE_DRS, []);
              list.unshift(saved);
              writeStore(STORE_DRS, list);

              if (d.invoiceId) {
                const siStore = readStore(STORE_SI_META, {});
                siStore[d.invoiceId] = { ...(siStore[d.invoiceId] || {}), drNo: saved.id };
                writeStore(STORE_SI_META, siStore);
              }

              toast(res.message || `Delivery Receipt ${saved.id} created.`);
              if (typeof opts.onCreated === "function") await opts.onCreated(saved);
              openDrPreviewModal(saved);
            } catch (err) {
              toast(err.message, "bad");
            }
          });
        }
        paint();
      },
      { wide: true }
    );
  }

  /* ── VIEWS ─────────────────────────────────────────────────────── */
  const views = {};

  /* 1. DASHBOARD */
  views.dashboard = async function (main) {
    const [invRes, pas2Res, suppliers, customers, invoices, pos, grns, stockEntries, recs] = await Promise.all([
      callMethod("inventory_app.inventory_service.get_inventory_items"),
      callMethod("inventory_app.stock_utils.get_pas2_valuation_report").catch(() => null),
      listResource("RVTI Supplier", ["name", "supplier_name"]),
      listResource("RVTI Customer", ["name", "customer_name"]),
      listResource("RVTI Sales Invoice", ["name", "customer", "posting_date", "status", "total_amount"]),
      listResource("RVTI Purchase Order", ["name", "supplier", "order_date", "status", "total_amount"]),
      listResource("RVTI Goods Received Note", ["name", "purchase_order", "received_date", "status"]),
      listResource("RVTI Stock Entry", ["name", "entry_type", "posting_date", "total_qty", "status"]),
      listResource("RVTI AI Recommendation", ["name", "project_type", "status", "modified"]),
    ]);
    const drs = readStore(STORE_DRS, []);

    const pas2Map = new Map(((pas2Res && pas2Res.items) || []).map((r) => [r.item_code, r]));
    const items = (invRes.items || []).map((i) => {
      const p = pas2Map.get(i.item_code);
      return p
        ? {
            ...i,
            total_inventory_value: p.cost_basis_value,
            carrying_amount: p.carrying_amount,
            write_down_amount: p.write_down_loss,
            nrv: p.unit_nrv,
            lcnrv_unit_value: p.lcnrv_unit_value,
            is_impaired: p.is_impaired ? 1 : 0,
          }
        : i;
    });
    const totalUnits = items.reduce((s, i) => s + (Number(i.current_stock) || 0), 0);
    const totalCarrying = pas2Res?.summary?.total_carrying_amount ?? items.reduce((s, i) => s + (Number(i.carrying_amount) || Number(i.total_inventory_value) || 0), 0);
    const totalSales = invoices.filter((i) => i.status === "Issued").reduce((s, i) => s + (Number(i.total_amount) || 0), 0);

    const donut = buildDonutSvg(items);

    const activity = [
      ...pos.map((p) => ({ av: "PO", title: `${p.name} (${p.status})`, sub: p.supplier, date: p.order_date || "" })),
      ...grns.map((g) => ({ av: "GR", title: `${g.name} (${g.status})`, sub: `For ${g.purchase_order}`, date: g.received_date || "" })),
      ...invoices.map((i) => ({ av: "SI", title: `${i.name} — ${money(i.total_amount)}`, sub: i.customer, date: i.posting_date || "" })),
      ...drs.map((d) => ({ av: "DR", title: `${d.id} — ${money(d.total_amount)}`, sub: d.client_name || d.project || "Delivery Receipt", date: d.isoDate || "" })),
      ...stockEntries.map((s) => ({ av: "SE", title: `${s.name} (${s.entry_type})`, sub: `${fmtNum(s.total_qty)} units`, date: s.posting_date || "" })),
      ...recs.map((r) => ({ av: "AI", title: `${r.name} — ${r.project_type}`, sub: `AI Status: ${r.status}`, date: String(r.modified || "").slice(0, 10) })),
    ]
      .sort((a, b) => String(b.date).localeCompare(String(a.date)))
      .slice(0, 6);

    const topItems = [...items]
      .sort((a, b) => (Number(b.carrying_amount) || Number(b.total_inventory_value) || 0) - (Number(a.carrying_amount) || Number(a.total_inventory_value) || 0))
      .slice(0, 6);

    main.innerHTML = `
      <div class="ph">
        <div>
          <h1>Dashboard</h1>
          <p>RVTI Inventory Management System Overview • Live MariaDB</p>
        </div>
        <div class="row">
          <a href="#ai-assistant" class="btn pri" data-route="ai-assistant">✨ Ask AI Recommender</a>
          <span class="pill p-good">${esc(BOOT.primaryRole)}</span>
        </div>
      </div>

      <div class="card">
        <div class="g g4" style="gap:0">
          <div class="kpi" style="padding:4px 18px 4px 0">
            <span class="l">Total Products</span>
            <span class="v">${items.length.toLocaleString()}</span>
            <span class="d up">${fmtNum(totalUnits)} total units on hand</span>
          </div>
          <div class="kpi" style="padding:4px 18px;border-left:1px solid var(--line)">
            <span class="l">Total Suppliers</span>
            <span class="v">${suppliers.length.toLocaleString()}</span>
            <span class="d up">Active RVTI vendors</span>
          </div>
          <div class="kpi" style="padding:4px 18px;border-left:1px solid var(--line)">
            <span class="l">Total Customers</span>
            <span class="v">${customers.length.toLocaleString()}</span>
            <span class="d up">Registered clients</span>
          </div>
          <div class="kpi" style="padding:4px 18px;border-left:1px solid var(--line)">
            <span class="l">${totalSales > 0 ? "Total Issued Sales" : "PAS 2 Inventory Value"}</span>
            <span class="v">${money(totalSales > 0 ? totalSales : totalCarrying)}</span>
            <span class="d up">${totalSales > 0 ? `Inventory Value: ${money(totalCarrying)}` : "LCNRV Balance Sheet Value"}</span>
          </div>
        </div>
      </div>

      <div class="g g12">
        <div class="card">
          <h2>Stock Status <a class="btn ghost sm" href="#products" data-route="products">View all products</a></h2>
          ${donut.svg}
          <div class="legend">${donut.legend}</div>
        </div>

        <div class="card">
          <h2>
            Inventory Overview
            <select id="overviewRange" aria-label="Timeframe" style="width:auto">
              <option value="1m">1 Month</option>
              <option value="6m" selected>6 Months</option>
              <option value="12m">12 Months</option>
            </select>
          </h2>
          <svg id="inventoryChart" class="ch" viewBox="0 0 640 240" role="img" aria-label="Inventory Overview Line chart"></svg>
          <div class="legend">
            <span><i style="background:var(--c1)"></i>Total Stock Units (${fmtNum(totalUnits)} current)</span>
          </div>
        </div>
      </div>

      <div class="g g12">
        <div class="card">
          <h2>Top Inventory Valuation <a class="btn ghost sm" href="#books" data-route="books">Open PAS 2 Books</a></h2>
          <div class="tw">
            <table id="dashItemsTable">
              <thead>
                <tr>
                  <th data-sort>Material</th>
                  <th data-sort>Code</th>
                  <th data-sort>Category</th>
                  <th data-sort class="num">On Hand</th>
                  <th data-sort class="num">Carrying Value</th>
                </tr>
              </thead>
              <tbody>
                ${topItems.length
                  ? topItems
                      .map(
                        (it) => `<tr>
                          <td><a class="t" href="#products" data-route="products">${esc(it.item_name)}</a></td>
                          <td class="mono">${esc(it.item_code)}</td>
                          <td>${esc(it.category)}</td>
                          <td class="num" data-v="${it.current_stock || 0}">${fmtNum(it.current_stock)} ${esc(it.unit)}</td>
                          <td class="num" data-v="${it.carrying_amount || it.total_inventory_value || 0}">${money(it.carrying_amount || it.total_inventory_value || 0)}</td>
                        </tr>`
                      )
                      .join("")
                  : `<tr><td colspan="5" style="text-align:center;color:var(--muted)">No products yet.</td></tr>`}
              </tbody>
            </table>
          </div>
        </div>

        <div class="card">
          <h2>Recent Activity <a class="btn ghost sm" href="#documents" data-route="documents">View all</a></h2>
          <ul class="list" id="recentActivityList">
            ${activity.length
              ? activity
                  .map(
                    (a) => `<li>
                      <span class="av">${esc(a.av)}</span>
                      <div class="grow">
                        <b>${esc(a.title)}</b>
                        <span>${esc(a.sub)}</span>
                      </div>
                      <span class="mono" style="color:var(--muted);font-size:12px">${esc(a.date || "Recent")}</span>
                    </li>`
                  )
                  .join("")
              : `<li style="color:var(--muted)">No recent transactions recorded yet.</li>`}
          </ul>
        </div>
      </div>
    `;

    const chartEl = $("#inventoryChart", main);
    renderLineChart(chartEl, "6m", totalUnits);
    $("#overviewRange", main)?.addEventListener("change", (e) => renderLineChart(chartEl, e.target.value, totalUnits));
    bindSortableTables(main);
  };

  /* 2. PRODUCTS */
  views.products = async function (main) {
    const [invRes, warehouses] = await Promise.all([
      callMethod("inventory_app.inventory_service.get_inventory_items"),
      listResource("RVTI Warehouse", ["name", "warehouse_name"]),
    ]);
    const items = invRes.items || [];
    let selectedCat = "All";

    function render() {
      const q = ($("#globalSearch")?.value || "").toLowerCase().trim();
      const filtered = items.filter(
        (it) =>
          (selectedCat === "All" || it.category === selectedCat) &&
          (!q || `${it.item_code} ${it.item_name} ${it.category} ${it.sku || ""}`.toLowerCase().includes(q))
      );
      const cats = ["All", "Aggregates", "Fluids", "Synthetics", "Other"];

      main.innerHTML = `
        <div class="ph">
          <div>
            <h1>Product Inventory</h1>
            <p>Centralized RVTI catalog with live stock, reorder levels, and PAS 2 valuations.</p>
          </div>
          <div class="row">
            ${canCreateItem() ? `<button type="button" class="btn pri" id="btnAddItem">+ Add Product</button>` : ""}
          </div>
        </div>

        <div class="card">
          <div class="toolbar">
            <div class="chips">
              ${cats
                .map((c) => {
                  const cnt = c === "All" ? items.length : items.filter((i) => i.category === c).length;
                  return `<button type="button" class="chip" data-cat="${esc(c)}" aria-pressed="${selectedCat === c}">${esc(c)} <b>${cnt}</b></button>`;
                })
                .join("")}
            </div>
          </div>

          <div class="tw">
            <table>
              <thead>
                <tr>
                  <th data-sort>Code</th>
                  <th data-sort>Product Name</th>
                  <th data-sort>Category</th>
                  <th data-sort class="num">Unit Price</th>
                  <th data-sort class="num">Stock</th>
                  <th data-sort class="num">Reorder</th>
                  <th data-sort>Status</th>
                  <th>Actions</th>
                </tr>
              </thead>
              <tbody>
                ${filtered.length
                  ? filtered
                      .map(
                        (it) => `<tr>
                          <td class="mono">${esc(it.item_code)}</td>
                          <td class="t">${esc(it.item_name)}<br><small style="color:var(--muted);font-weight:400">${esc(it.warehouse || "Main Warehouse")} • ${esc(it.unit)}</small></td>
                          <td>${esc(it.category)}</td>
                          <td class="num" data-v="${it.unit_price || 0}">${money(it.unit_price)}</td>
                          <td class="num" data-v="${it.current_stock || 0}">${fmtNum(it.current_stock)} ${esc(it.unit)}</td>
                          <td class="num" data-v="${it.reorder_level || 0}">${fmtNum(it.reorder_level)}</td>
                          <td>${statusPill(it.status)}</td>
                          <td>
                            ${canEditItem()
                              ? `<button type="button" class="btn sm" data-edit-item="${esc(it.item_code)}">Edit</button>
                                 <button type="button" class="btn sm" data-adj-item="${esc(it.item_code)}">Adjust</button>`
                              : `<span style="color:var(--muted);font-size:12px">View Only</span>`}
                          </td>
                        </tr>`
                      )
                      .join("")
                  : `<tr><td colspan="8" style="text-align:center;color:var(--muted)">No matching items found.</td></tr>`}
              </tbody>
            </table>
          </div>
        </div>
      `;

      $$("[data-cat]", main).forEach((b) =>
        b.addEventListener("click", () => {
          selectedCat = b.dataset.cat;
          render();
        })
      );
      $("#btnAddItem", main)?.addEventListener("click", () => openItemModal(null));
      $$("[data-edit-item]", main).forEach((b) =>
        b.addEventListener("click", () => openItemModal(items.find((x) => x.item_code === b.dataset.editItem)))
      );
      $$("[data-adj-item]", main).forEach((b) =>
        b.addEventListener("click", () => openAdjustModal(items.find((x) => x.item_code === b.dataset.adjItem)))
      );
      bindSortableTables(main);
    }

    function openItemModal(item) {
      const isNew = !item;
      const d = item || {
        item_code: "",
        item_name: "",
        category: "Aggregates",
        unit: "bags",
        unit_price: 0,
        standard_cost: 0,
        reorder_level: 10,
        warehouse: warehouses[0]?.name || "Main Warehouse",
        description: "",
      };
      openModal(
        isNew ? "Add New Product" : `Edit ${d.item_code}`,
        `<form id="itemForm" class="form">
          <div class="field"><label>Item Code *</label><input name="item_code" value="${esc(d.item_code)}" ${isNew ? "required" : "disabled"}></div>
          <div class="field"><label>Item Name *</label><input name="item_name" value="${esc(d.item_name)}" required></div>
          <div class="field"><label>Category *</label>
            <select name="category">
              ${["Aggregates", "Fluids", "Synthetics", "Other"].map((c) => `<option value="${c}" ${d.category === c ? "selected" : ""}>${c}</option>`).join("")}
            </select>
          </div>
          <div class="field"><label>Unit *</label>
            <select name="unit">
              ${["bags", "tons", "pcs", "liters", "kg", "m³", "L"].map((u) => `<option value="${u}" ${d.unit === u ? "selected" : ""}>${u}</option>`).join("")}
            </select>
          </div>
          <div class="field"><label>Selling Price (PHP) *</label><input type="number" step="0.01" min="0" name="unit_price" value="${esc(d.unit_price)}" required></div>
          <div class="field"><label>Standard Cost (PHP)</label><input type="number" step="0.01" min="0" name="standard_cost" value="${esc(d.standard_cost || 0)}"></div>
          <div class="field"><label>Reorder Level</label><input type="number" step="1" min="0" name="reorder_level" value="${esc(d.reorder_level || 0)}"></div>
          <div class="field"><label>Primary Warehouse</label>
            <select name="warehouse">
              ${warehouses.map((w) => `<option value="${esc(w.name)}" ${d.warehouse === w.name ? "selected" : ""}>${esc(w.warehouse_name || w.name)}</option>`).join("")}
            </select>
          </div>
          <div class="modal-foot full" style="grid-column:1/-1">
            <button type="button" class="btn" id="mCancel">Cancel</button>
            <button type="submit" class="btn pri">${isNew ? "Create Product" : "Save Changes"}</button>
          </div>
        </form>`,
        (body) => {
          $("#mCancel", body).addEventListener("click", closeModal);
          $("#itemForm", body).addEventListener("submit", async (e) => {
            e.preventDefault();
            const fd = new FormData(e.target);
            const payload = Object.fromEntries(fd.entries());
            try {
              const res = isNew
                ? await callMethod("inventory_app.inventory_service.create_item", payload)
                : await callMethod("inventory_app.inventory_service.update_item", { ...payload, item_code: d.item_code });
              if (res.status === "error") {
                toast(res.correction_prompt || res.message, "bad");
                return;
              }
              toast(res.message || "Product saved.");
              closeModal();
              views.products(main);
            } catch (err) {
              toast(err.message, "bad");
            }
          });
        }
      );
    }

    function openAdjustModal(item) {
      if (!item) return;
      openModal(
        `Adjust Stock — ${item.item_name}`,
        `<form id="adjForm" class="form">
          <div class="field full"><label>Current Stock</label><input value="${fmtNum(item.current_stock)} ${esc(item.unit)}" disabled></div>
          <div class="field full"><label>New Physical Count *</label><input type="number" step="0.01" min="0" name="new_qty" value="${esc(item.current_stock)}" required></div>
          <div class="field full"><label>Audit Reason *</label><input name="reason" placeholder="e.g., Physical cycle count adjustment" required></div>
          <div class="modal-foot full" style="grid-column:1/-1">
            <button type="button" class="btn" id="mCancel">Cancel</button>
            <button type="submit" class="btn pri">Apply Adjustment</button>
          </div>
        </form>`,
        (body) => {
          $("#mCancel", body).addEventListener("click", closeModal);
          $("#adjForm", body).addEventListener("submit", async (e) => {
            e.preventDefault();
            const fd = new FormData(e.target);
            try {
              const res = await callMethod("inventory_app.inventory_service.process_manual_adjustment", {
                item_code: item.item_code,
                new_qty: fd.get("new_qty"),
                reason: fd.get("reason"),
              });
              if (res.status === "error") {
                toast(res.correction_prompt || res.message, "bad");
                return;
              }
              toast(res.message);
              closeModal();
              views.products(main);
            } catch (err) {
              toast(err.message, "bad");
            }
          });
        }
      );
    }

    render();
    main._onSearch = render;
  };

  /* 3. SUPPLIERS, PURCHASE ORDERS & GRN */
  views.suppliers = async function (main) {
    const [suppliers, pos, grns, invRes, warehouses] = await Promise.all([
      listResource("RVTI Supplier", ["name", "supplier_name", "contact_person", "email", "phone", "address", "payment_terms", "tax_id"], "supplier_name asc"),
      listResource("RVTI Purchase Order", ["name", "supplier", "order_date", "status", "total_amount", "warehouse"]),
      listResource("RVTI Goods Received Note", ["name", "purchase_order", "supplier", "received_date", "delivery_note_no", "status", "has_discrepancy"]),
      callMethod("inventory_app.inventory_service.get_inventory_items"),
      listResource("RVTI Warehouse", ["name", "warehouse_name"]),
    ]);
    const items = invRes.items || [];
    let selectedSup = suppliers[0]?.name || "";
    let activeTab = "directory";

    function render() {
      const supObj = suppliers.find((s) => s.name === selectedSup) || suppliers[0];
      const supPOs = supObj ? pos.filter((p) => p.supplier === supObj.name) : [];
      const grnMetaStore = readStore(STORE_GRN_META, {});

      main.innerHTML = `
        <div class="ph">
          <div>
            <h1>Suppliers &amp; Procurement</h1>
            <p>Manage RVTI vendors, create Purchase Orders with AI duplicate checks, and print 18-column Summary GRNs.</p>
          </div>
          <div class="row">
            ${canPurchasing() ? `<button type="button" class="btn" id="btnNewSup">+ Add Supplier</button>
            <button type="button" class="btn pri" id="btnNewPO">+ New Purchase Order</button>
            <button type="button" class="btn" id="btnNewGRN">+ Acknowledge GRN</button>` : ""}
            <button type="button" class="btn" id="btnSumGRN" ${grns.length ? "" : "disabled"}>📄 Summary GRN Sheet</button>
          </div>
        </div>

        <div class="card">
          <div class="tabs" role="tablist">
            <button type="button" role="tab" data-tab="directory" aria-selected="${activeTab === "directory"}">Suppliers (${suppliers.length})</button>
            <button type="button" role="tab" data-tab="pos" aria-selected="${activeTab === "pos"}">Purchase Orders (${pos.length})</button>
            <button type="button" role="tab" data-tab="grns" aria-selected="${activeTab === "grns"}">Goods Received Notes (${grns.length})</button>
          </div>

          <div id="supTabBody"></div>
        </div>
      `;

      const body = $("#supTabBody", main);
      if (activeTab === "directory") {
        body.innerHTML = `
          <div class="split">
            <div class="ls">
              ${suppliers.length
                ? suppliers
                    .map(
                      (s) => `<div class="it ${supObj && s.name === supObj.name ? "on" : ""}" data-sup="${esc(s.name)}">
                        <b><span>${esc(s.supplier_name)}</span><span class="pill p-good">${esc(s.payment_terms || "Net 30")}</span></b>
                        <span>${esc(s.contact_person || s.email || s.address || "")}</span>
                      </div>`
                    )
                    .join("")
                : `<div style="padding:20px;color:var(--muted)">No suppliers found.</div>`}
            </div>
            <div class="pv">
              ${supObj
                ? `<div class="ph" style="margin-bottom:16px">
                    <div>
                      <h2 style="margin:0;font-size:20px">${esc(supObj.supplier_name)}</h2>
                      <p style="margin:4px 0 0;color:var(--muted)">${esc(supObj.address || "Philippines")}</p>
                    </div>
                    <span class="pill p-good">ACTIVE</span>
                  </div>
                  <dl class="facts" style="margin-bottom:22px">
                    <div><dt>Contact Person</dt><dd>${esc(supObj.contact_person || "-")}</dd></div>
                    <div><dt>Phone</dt><dd>${esc(supObj.phone || "-")}</dd></div>
                    <div><dt>Email</dt><dd>${esc(supObj.email || "-")}</dd></div>
                    <div><dt>Payment Terms</dt><dd>${esc(supObj.payment_terms || "Net 30")}</dd></div>
                    <div><dt>TIN / Tax ID</dt><dd class="mono">${esc(supObj.tax_id || "-")}</dd></div>
                  </dl>
                  <h3 style="margin-bottom:10px;font-size:14.5px">Purchase Orders for this Supplier</h3>
                  <div class="tw">
                    <table>
                      <thead><tr><th>PO Number</th><th>Date</th><th>Status</th><th class="num">Total</th></tr></thead>
                      <tbody>
                        ${supPOs.length
                          ? supPOs.map((p) => `<tr><td class="mono t">${esc(p.name)}</td><td>${esc(p.order_date)}</td><td>${statusPill(p.status)}</td><td class="num">${money(p.total_amount)}</td></tr>`).join("")
                          : `<tr><td colspan="4" style="color:var(--muted);text-align:center">No purchase orders recorded for this supplier yet.</td></tr>`}
                      </tbody>
                    </table>
                  </div>`
                : `<p style="color:var(--muted)">Select a supplier to inspect details.</p>`}
            </div>
          </div>`;

        $$("[data-sup]", body).forEach((el) =>
          el.addEventListener("click", () => {
            selectedSup = el.dataset.sup;
            render();
          })
        );
      } else if (activeTab === "pos") {
        body.innerHTML = `
          <div class="tw">
            <table>
              <thead><tr><th data-sort>PO #</th><th data-sort>Supplier</th><th data-sort>Date</th><th data-sort>Status</th><th data-sort class="num">Total Amount</th><th>Action</th></tr></thead>
              <tbody>
                ${pos.length
                  ? pos
                      .map(
                        (p) => `<tr>
                          <td class="mono t">${esc(p.name)}</td>
                          <td>${esc(p.supplier)}</td>
                          <td>${esc(p.order_date)}</td>
                          <td>${statusPill(p.status)}</td>
                          <td class="num" data-v="${p.total_amount || 0}">${money(p.total_amount)}</td>
                          <td>
                            ${canPurchasing() && p.status === "Draft" ? `<button type="button" class="btn sm pri" data-po-step="${esc(p.name)}" data-next="Pending Approval">Submit</button>` : ""}
                            ${canPurchasing() && p.status === "Pending Approval" ? `<button type="button" class="btn sm good" data-po-step="${esc(p.name)}" data-next="Issued">Issue PO</button>` : ""}
                            ${!canPurchasing() || (p.status !== "Draft" && p.status !== "Pending Approval") ? `<span style="color:var(--muted);font-size:12px">—</span>` : ""}
                          </td>
                        </tr>`
                      )
                      .join("")
                  : `<tr><td colspan="6" style="text-align:center;color:var(--muted)">No Purchase Orders yet. Click "+ New Purchase Order" to create one.</td></tr>`}
              </tbody>
            </table>
          </div>`;

        $$("[data-po-step]", body).forEach((b) =>
          b.addEventListener("click", async () => {
            try {
              await updateResource("RVTI Purchase Order", b.dataset.poStep, { status: b.dataset.next });
              toast(`PO ${b.dataset.poStep} updated to ${b.dataset.next}`);
              views.suppliers(main);
            } catch (err) {
              toast(err.message, "bad");
            }
          })
        );
      } else {
        body.innerHTML = `
          <div class="tw">
            <table>
              <thead><tr><th data-sort>GRN NO</th><th data-sort>P.O NO.</th><th data-sort>Supplier</th><th data-sort>Delivery Date</th><th>S.I. / D.R. No.</th><th data-sort>Status</th><th>Discrepancy</th><th>Action</th></tr></thead>
              <tbody>
                ${grns.length
                  ? grns
                      .map((g) => {
                        const gm = grnMetaStore[g.name] || {};
                        const siDr = `${gm.siNo || "N/A"} / ${gm.drNo || g.delivery_note_no || "N/A"}`;
                        return `<tr>
                          <td class="mono t">${esc(stripDocPrefix(g.name, "GRN-"))}</td>
                          <td class="mono">${esc(stripDocPrefix(g.purchase_order, "PO-"))}</td>
                          <td>${esc(g.supplier)}</td>
                          <td>${esc(fmtLongDate(gm.deliveryDate || g.received_date))}</td>
                          <td class="mono">${esc(siDr)}</td>
                          <td>${statusPill(g.status)}</td>
                          <td>${g.has_discrepancy ? `<span class="pill p-warn">Flagged</span>` : `<span class="pill p-good">Clean</span>`}</td>
                          <td><button type="button" class="btn sm pri" data-open-grn="${esc(g.name)}">Open PDF</button></td>
                        </tr>`;
                      })
                      .join("")
                  : `<tr><td colspan="8" style="text-align:center;color:var(--muted)">No GRNs recorded yet.</td></tr>`}
              </tbody>
            </table>
          </div>`;

        $$("[data-open-grn]", body).forEach((b) =>
          b.addEventListener("click", () =>
            openGrnPreviewModal(b.dataset.openGrn, {
              itemsList: items,
              suppliersList: suppliers,
              onUpdated: () => views.suppliers(main),
            })
          )
        );
      }

      $$("[data-tab]", main).forEach((t) =>
        t.addEventListener("click", () => {
          activeTab = t.dataset.tab;
          render();
        })
      );
      $("#btnNewSup", main)?.addEventListener("click", openSupplierModal);
      $("#btnNewPO", main)?.addEventListener("click", () => openPOModal());
      $("#btnNewGRN", main)?.addEventListener("click", openGRNModal);
      $("#btnSumGRN", main)?.addEventListener("click", () => openSummaryGrnModal(grns, items, suppliers));
      bindSortableTables(main);
    }

    function openSupplierModal() {
      openModal(
        "Add New Supplier",
        `<form id="supForm" class="form">
          <div class="field full"><label>Supplier Name *</label><input name="supplier_name" required></div>
          <div class="field"><label>Contact Person</label><input name="contact_person"></div>
          <div class="field"><label>Phone</label><input name="phone"></div>
          <div class="field"><label>Email</label><input type="email" name="email"></div>
          <div class="field"><label>Payment Terms</label>
            <select name="payment_terms">
              ${["COD", "Net 15", "Net 30", "Net 45", "Net 60"].map((p) => `<option value="${p}" ${p === "Net 30" ? "selected" : ""}>${p}</option>`).join("")}
            </select>
          </div>
          <div class="field"><label>TIN / Tax ID</label><input name="tax_id"></div>
          <div class="field full"><label>Address</label><input name="address"></div>
          <div class="modal-foot full" style="grid-column:1/-1">
            <button type="button" class="btn" id="mCancel">Cancel</button>
            <button type="submit" class="btn pri">Save Supplier</button>
          </div>
        </form>`,
        (body) => {
          $("#mCancel", body).addEventListener("click", closeModal);
          $("#supForm", body).addEventListener("submit", async (e) => {
            e.preventDefault();
            try {
              await createResource("RVTI Supplier", Object.fromEntries(new FormData(e.target).entries()));
              toast("Supplier created.");
              closeModal();
              views.suppliers(main);
            } catch (err) {
              toast(err.message, "bad");
            }
          });
        }
      );
    }

    function openPOModal(prefillLines = null) {
      const lines =
        Array.isArray(prefillLines) && prefillLines.length
          ? prefillLines.map((l) => {
              const it = items.find((x) => x.item_code === l.item);
              return {
                item: l.item,
                qty: Number(l.qty || l.shortage_qty || 10),
                rate: Number(it?.standard_cost || it?.moving_avg_cost || l.rate || 0),
              };
            })
          : [{ item: items[0]?.item_code || "", qty: 10, rate: items[0]?.standard_cost || items[0]?.unit_price || 0 }];
      openModal(
        "Create Purchase Order (AI Duplicate Guard)",
        `<div id="poDupAlert"></div>
        <form id="poForm" class="form">
          <div class="field"><label>Supplier *</label>
            <select name="supplier" required>
              ${suppliers.map((s) => `<option value="${esc(s.name)}">${esc(s.supplier_name)}</option>`).join("")}
            </select>
          </div>
          <div class="field"><label>Receiving Warehouse</label>
            <select name="warehouse">
              ${warehouses.map((w) => `<option value="${esc(w.name)}">${esc(w.warehouse_name || w.name)}</option>`).join("")}
            </select>
          </div>
          <div class="field full">
            <label>Order Items</label>
            <div id="poLinesBox"></div>
            <button type="button" class="btn sm" id="btnAddPOLine" style="margin-top:8px;align-self:flex-start">+ Add Line</button>
          </div>
          <div class="modal-foot full" style="grid-column:1/-1">
            <button type="button" class="btn" id="mCancel">Cancel</button>
            <button type="submit" class="btn pri">Create Draft PO</button>
          </div>
        </form>`,
        (body) => {
          async function checkDup() {
            const codes = lines.map((l) => l.item).filter(Boolean);
            if (!codes.length) return;
            try {
              const res = await callMethod("inventory_app.ai.duplicate_po_detector.check_duplicate_po", {
                items_json: JSON.stringify(codes),
              });
              $("#poDupAlert", body).innerHTML = res.has_duplicates
                ? `<div class="banner warn">⚠️ <div><strong>AI Duplicate PO Alert:</strong> ${esc(res.details)}</div></div>`
                : "";
            } catch (e) {}
          }

          function paintLines() {
            $("#poLinesBox", body).innerHTML = lines
              .map(
                (l, i) => `<div style="display:flex;gap:8px;margin-bottom:8px;align-items:center">
                  <select data-pi="${i}" style="flex:2">
                    ${items.map((it) => `<option value="${esc(it.item_code)}" ${l.item === it.item_code ? "selected" : ""}>${esc(it.item_name)} (${esc(it.item_code)})</option>`).join("")}
                  </select>
                  <input type="number" min="1" step="1" data-pq="${i}" value="${l.qty}" class="qty-input" title="Qty">
                  <input type="number" min="0" step="0.01" data-pr="${i}" value="${l.rate}" class="qty-input" title="Rate">
                  ${lines.length > 1 ? `<button type="button" class="btn sm" data-prm="${i}">✕</button>` : ""}
                </div>`
              )
              .join("");

            $$("[data-pi]", body).forEach((s) =>
              s.addEventListener("change", () => {
                const idx = Number(s.dataset.pi);
                lines[idx].item = s.value;
                const it = items.find((x) => x.item_code === s.value);
                if (it) lines[idx].rate = it.standard_cost || it.unit_price || 0;
                paintLines();
                checkDup();
              })
            );
            $$("[data-pq]", body).forEach((inp) =>
              inp.addEventListener("input", () => { lines[Number(inp.dataset.pq)].qty = Number(inp.value) || 0; })
            );
            $$("[data-pr]", body).forEach((inp) =>
              inp.addEventListener("input", () => { lines[Number(inp.dataset.pr)].rate = Number(inp.value) || 0; })
            );
            $$("[data-prm]", body).forEach((b) =>
              b.addEventListener("click", () => { lines.splice(Number(b.dataset.prm), 1); paintLines(); checkDup(); })
            );
          }

          paintLines();
          checkDup();
          $("#btnAddPOLine", body).addEventListener("click", () => {
            lines.push({ item: items[0]?.item_code || "", qty: 1, rate: items[0]?.standard_cost || 0 });
            paintLines();
            checkDup();
          });
          $("#mCancel", body).addEventListener("click", closeModal);
          $("#poForm", body).addEventListener("submit", async (e) => {
            e.preventDefault();
            const fd = new FormData(e.target);
            try {
              const created = await createResource("RVTI Purchase Order", {
                naming_series: "RVTI-PO-.YYYY.-.####",
                supplier: fd.get("supplier"),
                warehouse: fd.get("warehouse"),
                order_date: todayStr(),
                status: "Draft",
                items: lines.map((l) => ({ item: l.item, qty: l.qty, rate: l.rate })),
              });
              toast(`Purchase Order ${created.name} created as Draft.`);
              closeModal();
              activeTab = "pos";
              views.suppliers(main);
            } catch (err) {
              toast(err.message, "bad");
            }
          });
        }
      );
    }

    function openGRNModal() {
      const issuedPOs = pos.filter((p) => p.status === "Issued");
      if (!issuedPOs.length) {
        toast("No Issued Purchase Orders waiting for goods right now.", "warn");
        return;
      }
      let grnLines = [];
      openModal(
        "Acknowledge Goods Received Note (Official RVTI GRN)",
        `<form id="grnForm" class="form">
          <div class="field"><label>Issued Purchase Order *</label>
            <select name="purchase_order" id="grnPOSelect" required>
              ${issuedPOs.map((p) => `<option value="${esc(p.name)}">${esc(p.name)} — ${esc(p.supplier)}</option>`).join("")}
            </select>
          </div>
          <div class="field"><label>Receiving Warehouse</label>
            <select name="warehouse">
              ${warehouses.map((w) => `<option value="${esc(w.name)}">${esc(w.warehouse_name || w.name)}</option>`).join("")}
            </select>
          </div>
          <div class="field"><label>Delivery Date *</label><input type="date" name="delivery_date" value="${todayStr()}" required></div>
          <div class="field"><label>S.I. No. (Supplier Invoice #)</label><input type="text" name="si_number" placeholder="e.g. 9620 or N/A"></div>
          <div class="field"><label>D.R. No. (Supplier Delivery Receipt #)</label><input type="text" name="dr_number" placeholder="e.g. 44609 or N/A"></div>
          <div class="field"><label>Remarks</label><input type="text" name="remarks" placeholder="Delivery condition / notes"></div>
          <div class="field full" id="grnLinesWrap"><p style="color:var(--muted)">Loading PO items...</p></div>
          <details class="rvti-details full" style="grid-column:1/-1">
            <summary>Optional Check Payment Details (for Summary GRN Sheet)</summary>
            <div class="form" style="margin-top:10px">
              <div class="field"><label>Check No.</label><input type="text" name="check_no" placeholder="Optional"></div>
              <div class="field"><label>Check Releasing Date</label><input type="date" name="check_releasing_date"></div>
              <div class="field"><label>Date of Check</label><input type="date" name="date_of_check"></div>
            </div>
          </details>
          <div class="modal-foot full" style="grid-column:1/-1">
            <button type="button" class="btn" id="mCancel">Cancel</button>
            <button type="submit" class="btn good">Acknowledge &amp; Preview 18-Col GRN</button>
          </div>
        </form>`,
        (body) => {
          function syncGrnTotals() {
            grnLines.forEach((r, i) => {
              const acc = Number($(`[data-gr="${i}"]`, body)?.value || 0);
              const cost = Number($(`[data-gc="${i}"]`, body)?.value || 0);
              const remEl = $(`[data-grem="${i}"]`, body);
              const totEl = $(`[data-gtot="${i}"]`, body);
              if (totEl) totEl.textContent = moneyPlain(acc * cost);
              if (remEl) remEl.textContent = Math.max(0, (r.ordered_qty || 0) - ((r.previously_received || 0) + acc));
            });
          }

          async function loadPOItems(poName) {
            try {
              const [rows, poDoc] = await Promise.all([
                callMethod("inventory_app.rvti_inventory_app.doctype.rvti_goods_received_note.rvti_goods_received_note.get_po_items", { purchase_order: poName }),
                getResource("RVTI Purchase Order", poName).catch(() => ({ items: [] })),
              ]);
              grnLines = (rows || []).map((r) => {
                const poLine = (poDoc.items || []).find((p) => p.name === r.po_item || p.item === r.item) || {};
                const catItem = items.find((x) => x.item_code === r.item) || {};
                const unitCost = Number(poLine.rate || catItem.moving_avg_cost || catItem.standard_cost || 0);
                return {
                  ...r,
                  unitCost,
                  supplierDesc: String(r.item_name || r.item || "").toUpperCase(),
                };
              });
              $("#grnLinesWrap", body).innerHTML = grnLines.length
                ? `<div class="tw" style="margin:0"><table><thead><tr><th>Description (Buyer &amp; Supplier)</th><th>UOM</th><th class="num">Total Purch.</th><th class="num">Expected</th><th class="num">Received</th><th class="num">Rejected</th><th class="num">Unit Cost</th><th class="num">Total</th><th class="num">Rem. Bal.</th></tr></thead>
                    <tbody>${grnLines
                      .map((r, i) => {
                        const expected = (r.ordered_qty || 0) - (r.previously_received || 0);
                        return `<tr>
                          <td><b>${esc(r.item_name || r.item)}</b><br><input type="text" data-gs="${i}" value="${esc(r.supplierDesc)}" placeholder="Description (Supplier)" style="margin-top:4px;font-size:11.5px;padding:4px 8px"></td>
                          <td>${esc(String(r.unit || "PCS").toUpperCase())}</td>
                          <td class="num">${fmtNum(r.ordered_qty)}</td>
                          <td class="num">${fmtNum(expected)}</td>
                          <td class="num"><input type="number" min="0" step="1" class="qty-input" data-gr="${i}" value="${r.received_qty}"></td>
                          <td class="num"><input type="number" min="0" step="1" class="qty-input" data-gj="${i}" value="0"></td>
                          <td class="num"><input type="number" min="0" step="0.01" class="qty-input" data-gc="${i}" value="${r.unitCost}"></td>
                          <td class="num" data-gtot="${i}">${moneyPlain(r.received_qty * r.unitCost)}</td>
                          <td class="num" data-grem="${i}">${Math.max(0, (r.ordered_qty || 0) - ((r.previously_received || 0) + (r.received_qty || 0)))}</td>
                        </tr>`;
                      })
                      .join("")}</tbody></table></div>`
                : `<p style="color:var(--muted)">All items on this PO are already received.</p>`;
              $$("[data-gr], [data-gc]", body).forEach((inp) => inp.addEventListener("input", syncGrnTotals));
            } catch (err) {
              toast(err.message, "bad");
            }
          }

          loadPOItems(issuedPOs[0].name);
          $("#grnPOSelect", body).addEventListener("change", (e) => loadPOItems(e.target.value));
          $("#mCancel", body).addEventListener("click", closeModal);
          $("#grnForm", body).addEventListener("submit", async (e) => {
            e.preventDefault();
            if (!grnLines.length) return;
            const fd = new FormData(e.target);
            const linesMeta = {};
            grnLines.forEach((r, i) => {
              r.received_qty = Number($(`[data-gr="${i}"]`, body)?.value || 0);
              r.rejected_qty = Number($(`[data-gj="${i}"]`, body)?.value || 0);
              r.condition = r.rejected_qty > 0 ? "Damaged" : "Good";
              const supplierDesc = $(`[data-gs="${i}"]`, body)?.value?.trim() || r.supplierDesc;
              const unitCost = Number($(`[data-gc="${i}"]`, body)?.value || r.unitCost || 0);
              linesMeta[r.item] = { supplierDesc, unitCost };
            });
            try {
              const delivDate = fd.get("delivery_date") || todayStr();
              const drNo = String(fd.get("dr_number") || "").trim();
              const doc = await createResource("RVTI Goods Received Note", {
                naming_series: "RVTI-GRN-.YYYY.-.####",
                purchase_order: fd.get("purchase_order"),
                warehouse: fd.get("warehouse"),
                received_date: delivDate,
                delivery_note_no: drNo,
                status: "Draft",
                items: grnLines,
              });
              await updateResource("RVTI Goods Received Note", doc.name, { status: "Pending Sign-off" });
              await updateResource("RVTI Goods Received Note", doc.name, {
                status: "Acknowledged",
                resolution: doc.has_discrepancy ? "Confirm Accepted Quantities" : "",
                discrepancy_note: doc.has_discrepancy ? fd.get("remarks") || "Verified on delivery intake." : fd.get("remarks") || "",
              });

              const store = readStore(STORE_GRN_META, {});
              store[doc.name] = {
                deliveryDate: delivDate,
                siNo: String(fd.get("si_number") || "").trim(),
                drNo,
                checkReleasingDate: String(fd.get("check_releasing_date") || ""),
                checkNo: String(fd.get("check_no") || "").trim(),
                dateOfCheck: String(fd.get("date_of_check") || ""),
                remarks: String(fd.get("remarks") || "").trim(),
                linesMeta,
              };
              writeStore(STORE_GRN_META, store);

              toast(`GRN ${doc.name} acknowledged and inventory updated!`);
              activeTab = "grns";
              await views.suppliers(main);
              openGrnPreviewModal(doc.name, { itemsList: items, suppliersList: suppliers, onUpdated: () => views.suppliers(main) });
            } catch (err) {
              toast(err.message, "bad");
            }
          });
        },
        { wide: true }
      );
    }

    render();
    if (pendingPoPrefill && canPurchasing()) {
      const pre = pendingPoPrefill;
      pendingPoPrefill = null;
      activeTab = "pos";
      render();
      openPOModal(pre);
    }
  };

  /* 4. CUSTOMERS, SALES INVOICES & DELIVERY RECEIPTS */
  views.customers = async function (main) {
    const [customers, invoices, invRes] = await Promise.all([
      listResource("RVTI Customer", ["name", "customer_name", "contact_person", "email", "phone", "billing_address", "shipping_address", "notes"], "customer_name asc"),
      listResource("RVTI Sales Invoice", ["name", "customer", "posting_date", "status", "total_amount", "stock_deducted", "remarks"]),
      callMethod("inventory_app.inventory_service.get_inventory_items"),
    ]);
    const items = invRes.items || [];
    let activeTab = "invoices";

    function render() {
      const q = ($("#globalSearch")?.value || "").toLowerCase().trim();
      const drs = readStore(STORE_DRS, []);
      const siMetaStore = readStore(STORE_SI_META, {});

      main.innerHTML = `
        <div class="ph">
          <div>
            <h1>Customers &amp; Sales</h1>
            <p>Manage RVTI clients, issue 12% VAT Sales Invoices, and generate official Delivery Receipts.</p>
          </div>
          <div class="row">
            ${canSales() ? `<button type="button" class="btn" id="btnNewCust">+ Add Customer</button>
            <button type="button" class="btn" id="btnNewDR">📦 Create Delivery Receipt</button>
            <button type="button" class="btn pri" id="btnNewInv">+ New Sales Invoice</button>` : ""}
          </div>
        </div>

        <div class="card">
          <div class="tabs" role="tablist">
            <button type="button" role="tab" data-ctab="invoices" aria-selected="${activeTab === "invoices"}">Sales Invoices (${invoices.length})</button>
            <button type="button" role="tab" data-ctab="drs" aria-selected="${activeTab === "drs"}">Delivery Receipts (${drs.length})</button>
            <button type="button" role="tab" data-ctab="customers" aria-selected="${activeTab === "customers"}">Customer Directory (${customers.length})</button>
          </div>
          <div id="custTabBody"></div>
        </div>
      `;

      const body = $("#custTabBody", main);
      if (activeTab === "invoices") {
        const list = invoices.filter((i) => !q || `${i.name} ${i.customer} ${i.status}`.toLowerCase().includes(q));
        body.innerHTML = `
          <div class="tw">
            <table>
              <thead><tr><th data-sort>Invoice #</th><th data-sort>Customer</th><th data-sort>Date</th><th data-sort>D.R. #</th><th data-sort>Status</th><th data-sort class="num">Total Due</th><th>Actions</th></tr></thead>
              <tbody>
                ${list.length
                  ? list
                      .map((inv) => {
                        const rMeta = unpackRemarksMeta(inv.remarks).meta;
                        const sMeta = siMetaStore[inv.name] || {};
                        const drNo = sMeta.drNo || rMeta.drNo || "-";
                        return `<tr>
                          <td class="mono t">${esc(stripDocPrefix(inv.name, "INV-"))}</td>
                          <td>${esc(inv.customer)}</td>
                          <td>${esc(fmtSlashDate(inv.posting_date))}</td>
                          <td class="mono">${esc(drNo)}</td>
                          <td>${statusPill(inv.status)}</td>
                          <td class="num" data-v="${inv.total_amount || 0}">${money(inv.total_amount)}</td>
                          <td>
                            <button type="button" class="btn sm pri" data-open-inv="${esc(inv.name)}">Open PDF</button>
                            ${canSales() ? `<button type="button" class="btn sm" data-dr-inv="${esc(inv.name)}">Create DR</button>` : ""}
                            ${canSales() && inv.status === "Draft" ? `<button type="button" class="btn sm good" data-issue-inv="${esc(inv.name)}">Issue</button>` : ""}
                          </td>
                        </tr>`;
                      })
                      .join("")
                  : `<tr><td colspan="7" style="text-align:center;color:var(--muted)">No sales invoices recorded yet.</td></tr>`}
              </tbody>
            </table>
          </div>`;

        $$("[data-open-inv]", body).forEach((b) =>
          b.addEventListener("click", () =>
            openInvoicePreviewModal(b.dataset.openInv, {
              customersList: customers,
              itemsList: items,
              invoicesList: invoices,
              onDrCreated: () => {
                activeTab = "drs";
                views.customers(main);
              },
            })
          )
        );
        $$("[data-dr-inv]", body).forEach((b) =>
          b.addEventListener("click", async () => {
            const fullInv = await getResource("RVTI Sales Invoice", b.dataset.drInv).catch(() => invoices.find((x) => x.name === b.dataset.drInv));
            openDrCreateModal({
              prefillInvoice: fullInv,
              customersList: customers,
              itemsList: items,
              invoicesList: invoices,
              onCreated: () => {
                activeTab = "drs";
                views.customers(main);
              },
            });
          })
        );
        $$("[data-issue-inv]", body).forEach((b) =>
          b.addEventListener("click", async () => {
            try {
              await updateResource("RVTI Sales Invoice", b.dataset.issueInv, { status: "Issued" });
              toast(`Invoice ${b.dataset.issueInv} issued & stock updated.`);
              views.customers(main);
            } catch (err) {
              toast(err.message, "bad");
            }
          })
        );
      } else if (activeTab === "drs") {
        const list = drs.filter((r) => !q || `${r.id} ${r.client_name || ""} ${r.project || ""}`.toLowerCase().includes(q));
        body.innerHTML = `
          <div class="tw">
            <table>
              <thead><tr><th data-sort>DR No.</th><th data-sort>Date</th><th data-sort>Client Name</th><th data-sort>Project</th><th data-sort>Term</th><th data-sort class="num">Total Amount</th><th>Action</th></tr></thead>
              <tbody>
                ${list.length
                  ? list
                      .map(
                        (r) => `<tr>
                          <td class="mono t">${esc(r.dr_number || r.id)}</td>
                          <td>${esc(r.date || fmtSlashDate(r.isoDate))}</td>
                          <td>${esc(r.client_name || r.clientName)}</td>
                          <td>${esc(r.project || r.project_name || "-")}</td>
                          <td>${esc(r.term || "-")}</td>
                          <td class="num" data-v="${r.total_amount || 0}">${money(r.total_amount)}</td>
                          <td><button type="button" class="btn sm pri" data-open-dr="${esc(r.id)}">Open PDF</button></td>
                        </tr>`
                      )
                      .join("")
                  : `<tr><td colspan="7" style="text-align:center;color:var(--muted)">No Delivery Receipts yet. Click "📦 Create Delivery Receipt" to issue one.</td></tr>`}
              </tbody>
            </table>
          </div>`;

        $$("[data-open-dr]", body).forEach((b) =>
          b.addEventListener("click", () => {
            const dr = drs.find((x) => x.id === b.dataset.openDr);
            if (dr) openDrPreviewModal(dr);
          })
        );
      } else {
        const list = customers.filter((c) => !q || `${c.customer_name} ${c.contact_person || ""} ${c.billing_address || ""}`.toLowerCase().includes(q));
        body.innerHTML = `
          <div class="tw">
            <table>
              <thead><tr><th data-sort>Customer</th><th data-sort>Contact Person</th><th data-sort>Phone</th><th data-sort>Email</th><th>Billing Address</th></tr></thead>
              <tbody>
                ${list.length
                  ? list
                      .map(
                        (c) => `<tr>
                          <td class="t">${esc(c.customer_name)}</td>
                          <td>${esc(c.contact_person || "-")}</td>
                          <td class="mono">${esc(c.phone || "-")}</td>
                          <td>${esc(c.email || "-")}</td>
                          <td>${esc(c.billing_address || "-")}</td>
                        </tr>`
                      )
                      .join("")
                  : `<tr><td colspan="5" style="text-align:center;color:var(--muted)">No customers found.</td></tr>`}
              </tbody>
            </table>
          </div>`;
      }

      $$("[data-ctab]", main).forEach((t) =>
        t.addEventListener("click", () => {
          activeTab = t.dataset.ctab;
          render();
        })
      );
      $("#btnNewCust", main)?.addEventListener("click", openCustomerModal);
      $("#btnNewDR", main)?.addEventListener("click", () =>
        openDrCreateModal({
          customersList: customers,
          itemsList: items,
          invoicesList: invoices,
          onCreated: () => {
            activeTab = "drs";
            views.customers(main);
          },
        })
      );
      $("#btnNewInv", main)?.addEventListener("click", openInvoiceModal);
      bindSortableTables(main);
    }

    function openCustomerModal() {
      openModal(
        "Add New Customer",
        `<form id="custForm" class="form">
          <div class="field full"><label>Customer Name *</label><input name="customer_name" required></div>
          <div class="field"><label>Contact Person</label><input name="contact_person"></div>
          <div class="field"><label>Phone</label><input name="phone"></div>
          <div class="field full"><label>Email</label><input type="email" name="email"></div>
          <div class="field full"><label>Billing Address</label><input name="billing_address"></div>
          <div class="field full"><label>Shipping Address</label><input name="shipping_address"></div>
          <div class="modal-foot full" style="grid-column:1/-1">
            <button type="button" class="btn" id="mCancel">Cancel</button>
            <button type="submit" class="btn pri">Save Customer</button>
          </div>
        </form>`,
        (body) => {
          $("#mCancel", body).addEventListener("click", closeModal);
          $("#custForm", body).addEventListener("submit", async (e) => {
            e.preventDefault();
            try {
              await createResource("RVTI Customer", Object.fromEntries(new FormData(e.target).entries()));
              toast("Customer added.");
              closeModal();
              activeTab = "customers";
              views.customers(main);
            } catch (err) {
              toast(err.message, "bad");
            }
          });
        }
      );
    }

    function openInvoiceModal() {
      const c0 = customers[0] || {};
      const actor = BOOT.userFullname || BOOT.currentUser || "";
      const state = {
        customer: c0.name || "",
        posting_date: todayStr(),
        soldTo: {
          companyName: c0.customer_name || c0.name || "",
          address: c0.billing_address || "",
          contactPerson: c0.contact_person || "",
          contactNo: c0.phone || "",
        },
        deliverTo: {
          address: c0.shipping_address || c0.billing_address || "",
          contactPerson: c0.contact_person || "",
          contactNo: c0.phone || "",
        },
        poNo: "",
        drNo: "",
        terms: "30 DAYS",
        salesPerson: actor,
        taxType: "VATable",
        preparedBy: actor,
        checkedBy: "",
        approvedBy: "",
      };
      const lines = [{ item: items[0]?.item_code || "", qty: 1, rate: items[0]?.unit_price || 0 }];

      openModal(
        "Generate Sales Invoice (Official RVTI Format)",
        `<form id="invForm" class="form">
          <div class="field"><label>Customer (Master Record) *</label>
            <select name="customer" id="siCustSelect" required>
              ${customers.map((c) => `<option value="${esc(c.name)}" ${state.customer === c.name ? "selected" : ""}>${esc(c.customer_name)}</option>`).join("")}
            </select>
          </div>
          <div class="field"><label>Invoice Date *</label><input type="date" id="siDate" value="${esc(state.posting_date)}" required></div>

          <div class="field"><label>Sold To — Company Name</label><input id="siSoldCo" value="${esc(state.soldTo.companyName)}"></div>
          <div class="field"><label>Sold To — Address</label><input id="siSoldAddr" value="${esc(state.soldTo.address)}"></div>
          <div class="field"><label>Sold To — Contact Person</label><input id="siSoldCp" value="${esc(state.soldTo.contactPerson)}"></div>
          <div class="field"><label>Sold To — Contact Number</label><input id="siSoldPh" value="${esc(state.soldTo.contactNo)}"></div>

          <div class="field"><label>Deliver To — Address</label><input id="siDelAddr" value="${esc(state.deliverTo.address)}"></div>
          <div class="field"><label>Deliver To — Contact &amp; Phone</label>
            <div style="display:flex;gap:8px">
              <input id="siDelCp" value="${esc(state.deliverTo.contactPerson)}" placeholder="Contact Person">
              <input id="siDelPh" value="${esc(state.deliverTo.contactNo)}" placeholder="Contact Number">
            </div>
          </div>

          <div class="field"><label>P.O. # &amp; D.R. #</label>
            <div style="display:flex;gap:8px">
              <input id="siPoNo" value="${esc(state.poNo)}" placeholder="P.O. # (e.g. 25-0263)">
              <input id="siDrNo" value="${esc(state.drNo)}" placeholder="D.R. # (Optional)">
            </div>
          </div>
          <div class="field"><label>Terms &amp; Sales Person</label>
            <div style="display:flex;gap:8px">
              <input id="siTerms" value="${esc(state.terms)}" placeholder="30 DAYS" style="max-width:130px">
              <input id="siSalesPerson" value="${esc(state.salesPerson)}" placeholder="Sales Person">
            </div>
          </div>

          <div class="field full">
            <label>Invoice Items (Checked Against Live Stock)</label>
            <div id="invLinesBox"></div>
            <button type="button" class="btn sm" id="btnAddInvLine" style="margin-top:8px;align-self:flex-start">+ Add Item</button>
          </div>

          <div class="field"><label>Tax Classification</label>
            <select id="siTaxType">
              <option value="VATable" selected>VATable Sales (12% VAT Inclusive)</option>
              <option value="VAT Exempt">VAT Exempt Sales</option>
              <option value="Zero Rated">Zero Rated Sales</option>
            </select>
            <span class="hint" id="siTaxPreview"></span>
          </div>
          <div class="field"><label>Signatories (Prepared / Checked / Approved)</label>
            <div style="display:flex;gap:8px">
              <input id="siPrep" value="${esc(state.preparedBy)}" placeholder="Prepared by">
              <input id="siChk" value="${esc(state.checkedBy)}" placeholder="Checked by">
              <input id="siApp" value="${esc(state.approvedBy)}" placeholder="Approved by">
            </div>
          </div>

          <div class="modal-foot full" style="grid-column:1/-1">
            <button type="button" class="btn" id="mCancel">Cancel</button>
            <button type="submit" class="btn pri">Save, Issue &amp; Preview Invoice</button>
          </div>
        </form>`,
        (body) => {
          function syncTaxHint() {
            const total = lines.reduce((s, l) => s + (Number(l.qty) || 0) * (Number(l.rate) || 0), 0);
            const taxType = $("#siTaxType", body).value;
            const hint = $("#siTaxPreview", body);
            if (!hint) return;
            if (taxType === "VATable") {
              const vatable = Math.round((total / 1.12) * 100) / 100;
              const vat = Math.round((total - vatable) * 100) / 100;
              hint.textContent = `Total Due: ${money(total)} | VATable: ${money(vatable)} | VAT (12%): ${money(vat)}`;
            } else {
              hint.textContent = `${taxType}: ${money(total)}`;
            }
          }

          function paintLines() {
            $("#invLinesBox", body).innerHTML = lines
              .map((l, i) => {
                const it = items.find((x) => x.item_code === l.item);
                const avail = it ? Number(it.current_stock || 0) : 0;
                const over = l.qty > avail;
                return `<div style="display:flex;gap:8px;margin-bottom:8px;align-items:center;flex-wrap:wrap">
                  <select data-ii="${i}" style="flex:2;min-width:200px">
                    ${items.map((x) => `<option value="${esc(x.item_code)}" ${l.item === x.item_code ? "selected" : ""}>${esc(x.item_name)} (Avail: ${fmtNum(x.current_stock)} ${esc(x.unit)})</option>`).join("")}
                  </select>
                  <input type="number" min="1" step="1" data-iq="${i}" value="${l.qty}" class="qty-input" title="Qty">
                  <input type="number" min="0" step="0.01" data-ir="${i}" value="${l.rate}" class="qty-input" title="Rate">
                  ${over ? `<span class="pill p-bad">Max ${avail}</span>` : `<span class="pill p-good">OK</span>`}
                  ${lines.length > 1 ? `<button type="button" class="btn sm" data-irm="${i}">✕</button>` : ""}
                </div>`;
              })
              .join("");

            $$("[data-ii]", body).forEach((s) =>
              s.addEventListener("change", () => {
                const idx = Number(s.dataset.ii);
                lines[idx].item = s.value;
                const it = items.find((x) => x.item_code === s.value);
                if (it) lines[idx].rate = it.unit_price || 0;
                paintLines();
              })
            );
            $$("[data-iq]", body).forEach((inp) =>
              inp.addEventListener("change", () => {
                lines[Number(inp.dataset.iq)].qty = Number(inp.value) || 0;
                paintLines();
              })
            );
            $$("[data-ir]", body).forEach((inp) =>
              inp.addEventListener("input", () => {
                lines[Number(inp.dataset.ir)].rate = Number(inp.value) || 0;
                syncTaxHint();
              })
            );
            $$("[data-irm]", body).forEach((b) =>
              b.addEventListener("click", () => {
                lines.splice(Number(b.dataset.irm), 1);
                paintLines();
              })
            );
            syncTaxHint();
          }

          $("#siCustSelect", body).addEventListener("change", (e) => {
            const c = customers.find((x) => x.name === e.target.value);
            if (!c) return;
            $("#siSoldCo", body).value = c.customer_name || c.name || "";
            $("#siSoldAddr", body).value = c.billing_address || "";
            $("#siSoldCp", body).value = c.contact_person || "";
            $("#siSoldPh", body).value = c.phone || "";
            $("#siDelAddr", body).value = c.shipping_address || c.billing_address || "";
            $("#siDelCp", body).value = c.contact_person || "";
            $("#siDelPh", body).value = c.phone || "";
          });
          $("#siTaxType", body).addEventListener("change", syncTaxHint);

          paintLines();
          $("#btnAddInvLine", body).addEventListener("click", () => {
            lines.push({ item: items[0]?.item_code || "", qty: 1, rate: items[0]?.unit_price || 0 });
            paintLines();
          });
          $("#mCancel", body).addEventListener("click", closeModal);
          $("#invForm", body).addEventListener("submit", async (e) => {
            e.preventDefault();
            const cust = $("#siCustSelect", body).value;
            const total = lines.reduce((s, l) => s + (Number(l.qty) || 0) * (Number(l.rate) || 0), 0);
            const taxType = $("#siTaxType", body).value;
            let vatableSales = 0, vatExemptSales = 0, zeroRatedSales = 0, vatAmount = 0;
            if (taxType === "VAT Exempt") vatExemptSales = total;
            else if (taxType === "Zero Rated") zeroRatedSales = total;
            else {
              vatableSales = Math.round((total / 1.12) * 100) / 100;
              vatAmount = Math.round((total - vatableSales) * 100) / 100;
            }
            const siMeta = {
              soldTo: {
                companyName: $("#siSoldCo", body).value.trim(),
                address: $("#siSoldAddr", body).value.trim(),
                contactPerson: $("#siSoldCp", body).value.trim(),
                contactNo: $("#siSoldPh", body).value.trim(),
              },
              deliverTo: {
                address: $("#siDelAddr", body).value.trim(),
                contactPerson: $("#siDelCp", body).value.trim(),
                contactNo: $("#siDelPh", body).value.trim(),
              },
              poNo: $("#siPoNo", body).value.trim(),
              drNo: $("#siDrNo", body).value.trim(),
              terms: $("#siTerms", body).value.trim() || "30 DAYS",
              salesPerson: $("#siSalesPerson", body).value.trim(),
              taxType,
              vatableSales,
              vatExemptSales,
              zeroRatedSales,
              vatAmount,
              preparedBy: $("#siPrep", body).value.trim(),
              checkedBy: $("#siChk", body).value.trim(),
              approvedBy: $("#siApp", body).value.trim(),
            };
            try {
              const doc = await createResource("RVTI Sales Invoice", {
                customer: cust,
                posting_date: $("#siDate", body).value || todayStr(),
                status: "Draft",
                remarks: packRemarksMeta("", siMeta),
                items: lines.map((l) => ({ item: l.item, qty: l.qty, rate: l.rate })),
              });
              await updateResource("RVTI Sales Invoice", doc.name, { status: "Issued" });

              const store = readStore(STORE_SI_META, {});
              store[doc.name] = siMeta;
              writeStore(STORE_SI_META, store);

              toast(`Invoice ${doc.name} issued & inventory deducted.`);
              activeTab = "invoices";
              await views.customers(main);
              openInvoicePreviewModal(doc.name, {
                customersList: customers,
                itemsList: items,
                invoicesList: invoices,
                onDrCreated: () => {
                  activeTab = "drs";
                  views.customers(main);
                },
              });
            } catch (err) {
              toast(err.message, "bad");
            }
          });
        },
        { wide: true }
      );
    }

    render();
    main._onSearch = render;
  };

  /* 5. BOOKS (PAS 2 VALUATION + STOCK LEDGER) */
  views.books = async function (main) {
    const [invRes, pas2Res, stockEntries] = await Promise.all([
      callMethod("inventory_app.inventory_service.get_inventory_items"),
      callMethod("inventory_app.stock_utils.get_pas2_valuation_report").catch(() => null),
      listResource("RVTI Stock Entry", ["name", "entry_type", "posting_date", "supplier", "customer", "reference_doc", "total_qty", "total_value", "status"]),
    ]);
    const pas2Map = new Map(((pas2Res && pas2Res.items) || []).map((r) => [r.item_code, r]));
    const items = (invRes.items || []).map((i) => {
      const p = pas2Map.get(i.item_code);
      return p
        ? {
            ...i,
            moving_avg_cost: p.unit_cost,
            nrv: p.unit_nrv,
            lcnrv_unit_value: p.lcnrv_unit_value,
            total_inventory_value: p.cost_basis_value,
            carrying_amount: p.carrying_amount,
            write_down_amount: p.write_down_loss,
            is_impaired: p.is_impaired ? 1 : 0,
          }
        : i;
    });
    const totalCostVal = pas2Res?.summary?.total_cost_basis ?? items.reduce((s, i) => s + (Number(i.total_inventory_value) || 0), 0);
    const totalCarrying = pas2Res?.summary?.total_carrying_amount ?? items.reduce((s, i) => s + (Number(i.carrying_amount) || 0), 0);
    const totalWriteDown = pas2Res?.summary?.total_write_down_loss ?? items.reduce((s, i) => s + (Number(i.write_down_amount) || 0), 0);

    main.innerHTML = `
      <div class="ph">
        <div>
          <h1>Books &amp; PAS 2 Valuation</h1>
          <p>Lower of Cost and Net Realizable Value (LCNRV) compliance and stock movement ledger.</p>
        </div>
        <div class="row no-print">
          <button type="button" class="btn" id="btnExportCsv">⬇ Export CSV / Excel</button>
          <button type="button" class="btn pri" id="btnPrintPdf">🖨 Print / Save PDF</button>
        </div>
      </div>

      <div class="card">
        <div class="g g3" style="gap:0">
          <div class="kpi" style="padding:4px 18px 4px 0">
            <span class="l">Total Cost (Moving Avg)</span>
            <span class="v">${money(totalCostVal)}</span>
            <span class="d up">Weighted average basis</span>
          </div>
          <div class="kpi" style="padding:4px 18px;border-left:1px solid var(--line)">
            <span class="l">PAS 2 Carrying Value (LCNRV)</span>
            <span class="v">${money(totalCarrying)}</span>
            <span class="d up">Balance sheet inventory asset</span>
          </div>
          <div class="kpi" style="padding:4px 18px;border-left:1px solid var(--line)">
            <span class="l">Impairment Write-Down</span>
            <span class="v">${money(totalWriteDown)}</span>
            <span class="d ${totalWriteDown > 0 ? "down" : "up"}">${totalWriteDown > 0 ? "NRV < Cost detected" : "No impairments"}</span>
          </div>
        </div>
      </div>

      <div class="card">
        <h2>PAS 2 Inventory Valuation Ledger (LCNRV)</h2>
        <div class="tw">
          <table>
            <thead>
              <tr>
                <th data-sort>Code</th>
                <th data-sort>Item</th>
                <th data-sort class="num">On Hand</th>
                <th data-sort class="num">Moving Avg Cost</th>
                <th data-sort class="num">NRV</th>
                <th data-sort class="num">LCNRV Unit</th>
                <th data-sort class="num">Carrying Amount</th>
                <th data-sort>Basis</th>
              </tr>
            </thead>
            <tbody>
              ${items
                .map(
                  (i) => `<tr>
                    <td class="mono">${esc(i.item_code)}</td>
                    <td class="t">${esc(i.item_name)}</td>
                    <td class="num" data-v="${i.current_stock || 0}">${fmtNum(i.current_stock)} ${esc(i.unit)}</td>
                    <td class="num" data-v="${i.moving_avg_cost || 0}">${money(i.moving_avg_cost || i.standard_cost)}</td>
                    <td class="num" data-v="${i.nrv || 0}">${money(i.nrv)}</td>
                    <td class="num" data-v="${i.lcnrv_unit_value || 0}">${money(i.lcnrv_unit_value || i.moving_avg_cost)}</td>
                    <td class="num" data-v="${i.carrying_amount || 0}"><b>${money(i.carrying_amount || i.total_inventory_value)}</b></td>
                    <td>${i.is_impaired ? `<span class="pill p-warn">At NRV</span>` : `<span class="pill p-good">At Cost</span>`}</td>
                  </tr>`
                )
                .join("")}
            </tbody>
          </table>
        </div>
      </div>

      <div class="card">
        <h2>Stock Movement Ledger (${stockEntries.length} entries)</h2>
        <div class="tw">
          <table>
            <thead><tr><th data-sort>Entry #</th><th data-sort>Type</th><th data-sort>Date</th><th data-sort>Reference</th><th data-sort class="num">Total Qty</th><th data-sort class="num">Total Value</th><th data-sort>Status</th></tr></thead>
            <tbody>
              ${stockEntries.length
                ? stockEntries
                    .map(
                      (s) => `<tr>
                        <td class="mono t">${esc(s.name)}</td>
                        <td>${esc(s.entry_type)}</td>
                        <td>${esc(s.posting_date)}</td>
                        <td class="mono">${esc(s.reference_doc || s.supplier || s.customer || "-")}</td>
                        <td class="num">${fmtNum(s.total_qty)}</td>
                        <td class="num">${money(s.total_value)}</td>
                        <td>${statusPill(s.status)}</td>
                      </tr>`
                    )
                    .join("")
                : `<tr><td colspan="7" style="text-align:center;color:var(--muted)">No stock entries recorded yet.</td></tr>`}
            </tbody>
          </table>
        </div>
      </div>
    `;

    $("#btnExportCsv", main)?.addEventListener("click", () => {
      const headers = ["Code", "Item", "Category", "On Hand", "Unit", "Moving Avg Cost", "Unit Price", "NRV", "LCNRV Unit", "Carrying Amount", "Write-Down"];
      const rows = items.map((i) => [
        i.item_code,
        `"${String(i.item_name || "").replace(/"/g, '""')}"`,
        i.category,
        i.current_stock || 0,
        i.unit,
        i.moving_avg_cost || 0,
        i.unit_price || 0,
        i.nrv || 0,
        i.lcnrv_unit_value || 0,
        i.carrying_amount || 0,
        i.write_down_amount || 0,
      ]);
      const csv = [headers.join(","), ...rows.map((r) => r.join(","))].join("\n");
      const blob = new Blob([csv], { type: "text/csv;charset=utf-8;" });
      const a = document.createElement("a");
      a.href = URL.createObjectURL(blob);
      a.download = `RVTI_PAS2_Valuation_${todayStr()}.csv`;
      a.click();
      toast("PAS 2 Valuation CSV exported.");
    });

    $("#btnPrintPdf", main)?.addEventListener("click", () => window.print());
    bindSortableTables(main);
  };

  /* 6. DOCUMENTS HUB */
  views.documents = async function (main) {
    const [pos, grns, invs, stockEntries, recs, customers, suppliers, invRes] = await Promise.all([
      listResource("RVTI Purchase Order", ["name", "supplier", "order_date", "status", "total_amount"]),
      listResource("RVTI Goods Received Note", ["name", "purchase_order", "received_date", "status"]),
      listResource("RVTI Sales Invoice", ["name", "customer", "posting_date", "status", "total_amount"]),
      listResource("RVTI Stock Entry", ["name", "entry_type", "posting_date", "status", "total_value"]),
      listResource("RVTI AI Recommendation", ["name", "project_type", "status", "total_estimated_cost", "modified"]),
      listResource("RVTI Customer", ["name", "customer_name", "contact_person", "phone", "billing_address", "shipping_address"]),
      listResource("RVTI Supplier", ["name", "supplier_name"]),
      callMethod("inventory_app.inventory_service.get_inventory_items"),
    ]);
    const items = invRes.items || [];
    let selectedKind = "All";

    function render() {
      const drs = readStore(STORE_DRS, []);
      const docs = [
        ...pos.map((d) => ({ id: d.name, kind: "Purchase Orders", type: "Purchase Order", party: d.supplier, date: d.order_date, status: d.status, val: d.total_amount })),
        ...grns.map((d) => ({ id: d.name, kind: "GRNs", type: "Goods Received Note", party: d.purchase_order, date: d.received_date, status: d.status, val: null })),
        ...invs.map((d) => ({ id: d.name, kind: "Sales Invoices", type: "Sales Invoice", party: d.customer, date: d.posting_date, status: d.status, val: d.total_amount })),
        ...drs.map((d) => ({ id: d.id, kind: "Delivery Receipts", type: "Delivery Receipt", party: d.client_name || d.project || "-", date: d.isoDate || d.date, status: "Issued", val: d.total_amount, drObj: d })),
        ...stockEntries.map((d) => ({ id: d.name, kind: "Stock Entries", type: `Stock Entry (${d.entry_type})`, party: "-", date: d.posting_date, status: d.status, val: d.total_value })),
        ...recs.map((d) => ({ id: d.name, kind: "AI Plans", type: "AI Material Plan", party: d.project_type, date: String(d.modified || "").slice(0, 10), status: d.status, val: d.total_estimated_cost })),
      ].sort((a, b) => String(b.date || "").localeCompare(String(a.date || "")));

      const kinds = ["All", "GRNs", "Sales Invoices", "Delivery Receipts", "Purchase Orders", "Stock Entries", "AI Plans"];
      const q = ($("#globalSearch")?.value || "").toLowerCase().trim();
      const filtered = docs.filter(
        (d) =>
          (selectedKind === "All" || d.kind === selectedKind) &&
          (!q || `${d.id} ${d.type} ${d.party} ${d.status}`.toLowerCase().includes(q))
      );

      main.innerHTML = `
        <div class="ph">
          <div>
            <h1>Documents &amp; Official RVTI Forms</h1>
            <p>Unified register across Purchase Orders, 18-Column GRNs, 12% VAT Sales Invoices, Delivery Receipts, Stock Entries, and AI Plans.</p>
          </div>
          <div class="row">
            ${canTab("scanner") ? `<button type="button" class="btn" id="btnDocScanDraft">📷 Scan &amp; Auto-Fill Draft</button>` : ""}
            <button type="button" class="btn" id="btnDocSumGrn" ${grns.length ? "" : "disabled"}>📄 Summary GRN Sheet</button>
            ${canSales() ? `<button type="button" class="btn pri" id="btnDocNewDr">📦 Create Delivery Receipt</button>` : ""}
          </div>
        </div>
        <div class="card">
          <div class="toolbar">
            <div class="chips">
              ${kinds
                .map((k) => {
                  const cnt = k === "All" ? docs.length : docs.filter((d) => d.kind === k).length;
                  return `<button type="button" class="chip" data-kind="${esc(k)}" aria-pressed="${selectedKind === k}">${esc(k)} <b>${cnt}</b></button>`;
                })
                .join("")}
            </div>
          </div>
          <div class="tw">
            <table>
              <thead><tr><th data-sort>Document ID</th><th data-sort>Type</th><th data-sort>Reference / Party</th><th data-sort>Date</th><th data-sort>Status</th><th data-sort class="num">Value</th><th>Action</th></tr></thead>
              <tbody>
                ${filtered.length
                  ? filtered
                      .map((d) => {
                        let actionBtn = "";
                        if (d.kind === "GRNs") actionBtn = `<button type="button" class="btn sm pri" data-doc-grn="${esc(d.id)}">Open PDF</button>`;
                        else if (d.kind === "Sales Invoices") actionBtn = `<button type="button" class="btn sm pri" data-doc-si="${esc(d.id)}">Open PDF</button>`;
                        else if (d.kind === "Delivery Receipts") actionBtn = `<button type="button" class="btn sm pri" data-doc-dr="${esc(d.id)}">Open PDF</button>`;
                        return `<tr>
                          <td class="mono t">${esc(d.id)}</td>
                          <td>${esc(d.type)}</td>
                          <td>${esc(d.party)}</td>
                          <td>${esc(d.date || "-")}</td>
                          <td>${statusPill(d.status)}</td>
                          <td class="num">${d.val != null ? money(d.val) : "-"}</td>
                          <td>${actionBtn}</td>
                        </tr>`;
                      })
                      .join("")
                  : `<tr><td colspan="7" style="text-align:center;color:var(--muted)">No documents recorded yet.</td></tr>`}
              </tbody>
            </table>
          </div>
        </div>
      `;

      $$("[data-kind]", main).forEach((b) =>
        b.addEventListener("click", () => {
          selectedKind = b.dataset.kind;
          render();
        })
      );
      $("#btnDocSumGrn", main)?.addEventListener("click", () => openSummaryGrnModal(grns, items, suppliers));
      $("#btnDocScanDraft", main)?.addEventListener("click", () => openDocumentScanModal());
      $("#btnDocNewDr", main)?.addEventListener("click", () =>
        openDrCreateModal({
          customersList: customers,
          itemsList: items,
          invoicesList: invs,
          onCreated: () => render(),
        })
      );
      $$("[data-doc-grn]", main).forEach((b) =>
        b.addEventListener("click", () =>
          openGrnPreviewModal(b.dataset.docGrn, {
            itemsList: items,
            suppliersList: suppliers,
            onUpdated: () => render(),
          })
        )
      );
      $$("[data-doc-si]", main).forEach((b) =>
        b.addEventListener("click", () =>
          openInvoicePreviewModal(b.dataset.docSi, {
            customersList: customers,
            itemsList: items,
            invoicesList: invs,
            onDrCreated: () => render(),
          })
        )
      );
      $$("[data-doc-dr]", main).forEach((b) =>
        b.addEventListener("click", () => {
          const dr = drs.find((x) => x.id === b.dataset.docDr);
          if (dr) openDrPreviewModal(dr);
        })
      );
      bindSortableTables(main);
    }
    render();
    main._onSearch = render;
  };

  /* 7. AI ASSISTANT (MATERIAL RECOMMENDER + HITL + LOW-STOCK ALERTS) */
  views["ai-assistant"] = async function (main) {
    const [projectTypes, recs, lowAlerts] = await Promise.all([
      callMethod("inventory_app.ai.material_recommender.get_project_types"),
      listResource(
        "RVTI AI Recommendation",
        ["name", "project_type", "project_description", "status", "total_items", "total_estimated_cost", "items_in_stock", "items_shortage", "ai_confidence", "modified"],
        "creation desc"
      ),
      callMethod("inventory_app.ai.low_stock_alert.get_low_stock_items"),
    ]);

    let activeDoc = null;
    if (recs.length) {
      try {
        activeDoc = await getResource("RVTI AI Recommendation", recs[0].name);
      } catch (e) {}
    }

    async function selectRec(name) {
      activeDoc = await getResource("RVTI AI Recommendation", name);
      paint();
    }

    function paint() {
      const alertTotal = lowAlerts?.total_alerts || 0;
      const critical = lowAlerts?.critical || [];
      const warning = lowAlerts?.warning || [];

      main.innerHTML = `
        <div class="ph">
          <div>
            <h1>AI Copilot: Restock &amp; Material Estimator</h1>
            <p>Human-in-the-Loop (HITL) advisory: generate low-stock PO restock plans or dimensional RVTI construction chemical estimates, review duplicate PO flags, and approve.</p>
          </div>
          <div class="row">
            ${canHitlAI() ? `<button type="button" class="btn pri" id="btnGenRestock">🛒 Generate AI Restock Plan</button>` : ""}
            <span class="pill p-info">HITL Guarded</span>
            ${alertTotal > 0 ? `<span class="pill p-warn">${alertTotal} Low-Stock Alert(s)</span>` : `<span class="pill p-good">Stock Healthy</span>`}
          </div>
        </div>

        <!-- Model-Agnostic AI Agent Query Box -->
        <div class="card">
          <h2>💬 Ask RVTI AI Agent (Model-Agnostic LLM)</h2>
          <p style="margin:-4px 0 12px;color:var(--muted);font-size:13px">Ask natural-language questions over live inventory, PAS 2 carrying values, slow-moving stock, and demand forecasts. Switch provider/model freely without changing workflows.</p>
          <form id="aiAgentQueryForm" class="form">
            <div class="field">
              <label>LLM Provider</label>
              <select name="provider" id="aiAgentProvider">
                <option value="">Auto (Configured / Fallback)</option>
                <option value="fallback">RVTI Deterministic Fallback</option>
                <option value="openai">OpenAI / Compatible</option>
                <option value="anthropic">Anthropic Claude</option>
                <option value="gemini">Google Gemini</option>
                <option value="ollama">Local Ollama</option>
              </select>
            </div>
            <div class="field">
              <label>Question</label>
              <input name="query" id="aiAgentQueryInput" placeholder="e.g., Which items are at risk of stockout or low stock?" required />
            </div>
            <div class="field full" style="align-items:flex-start">
              <button type="submit" class="btn" id="btnAskAgent">Ask AI Agent</button>
            </div>
          </form>
          <div id="aiAgentAnswerBox" style="margin-top:10px"></div>
        </div>

        <!-- Prompt / Create Project Recommendation -->
        <div class="card">
          <h2>✨ Construction Material Estimator (Optional Project Scope)</h2>
          <p style="margin:-4px 0 12px;color:var(--muted);font-size:13px">Select a construction task and dimensions (or write dimensions like <code>6m x 6m waterproofing</code> in the scope note). Recommendations stay <b>Pending Review</b> until a human approves.</p>
          <form id="aiPromptForm" class="form">
            <div class="field full">
              <label>Project Scope / Dimensions Note</label>
              <input name="project_description" id="aiDescInput" placeholder="e.g., 50 sq.m roof deck waterproofing in Makati, or 15 cu.m foundation footing" />
            </div>
            <div class="field">
              <label>Project Type *</label>
              <select name="project_type" id="aiProjType" required>
                <option value="Custom">Auto-detect from scope note</option>
                ${(projectTypes || []).map((p) => `<option value="${esc(p.type)}" ${p.type === "General Construction" ? "selected" : ""}>${esc(p.type)} — ${esc(p.description)}</option>`).join("")}
              </select>
            </div>
            <div class="field">
              <label>Category Filter (Optional)</label>
              <select name="category_filter">
                <option value="">All Categories</option>
                <option value="Aggregates">Aggregates</option>
                <option value="Fluids">Fluids</option>
                <option value="Synthetics">Synthetics</option>
                <option value="Other">Other</option>
              </select>
            </div>
            <div class="field">
              <label>Area (sq. meters)</label>
              <input type="number" step="0.1" min="0" name="area_sqm" id="aiAreaInput" placeholder="Leave blank if typed above" />
            </div>
            <div class="field">
              <label>Volume (cu. meters) / Length (m)</label>
              <div style="display:flex;gap:8px">
                <input type="number" step="0.1" min="0" name="volume_cum" id="aiVolInput" placeholder="Volume (m³)" />
                <input type="number" step="0.1" min="0" name="length_m" id="aiLenInput" placeholder="Length (m)" />
              </div>
            </div>
            <div class="field full" style="align-items:flex-start">
              <button type="submit" class="btn pri" id="btnGenAI" ${canHitlAI() ? "" : "disabled"}>✨ Generate Project Estimate</button>
            </div>
          </form>
        </div>

        <!-- HITL Review Split Workspace -->
        <div class="card" style="padding:0">
          <div class="split">
            <div class="ls">
              <div style="padding:12px 16px;border-bottom:1px solid var(--line);font-weight:700;font-size:13px;color:var(--muted)">
                SAVED AI RECOMMENDATIONS (${recs.length})
              </div>
              ${recs.length
                ? recs
                    .map(
                      (r) => `<div class="it ${activeDoc && r.name === activeDoc.name ? "on" : ""}" data-rec="${esc(r.name)}">
                        <b><span class="mono" style="font-size:12.5px">${esc(r.name)}</span>${statusPill(r.status)}</b>
                        <span>${esc(r.project_type)} • ${r.total_items || 0} items • ${money(r.total_estimated_cost || 0)}</span>
                      </div>`
                    )
                    .join("")
                : `<div style="padding:20px;color:var(--muted)">No AI recommendations yet. Submit the form above to generate one!</div>`}
            </div>

            <div class="pv" id="aiReviewPane">
              ${renderReviewPane(activeDoc)}
            </div>
          </div>
        </div>

        <!-- Low Stock Radar -->
        ${alertTotal > 0
          ? `<div class="card">
              <h2>⚠️ Live Low-Stock Radar (${alertTotal} items at or below reorder threshold)</h2>
              <div class="tw">
                <table>
                  <thead><tr><th>Item</th><th>Warehouse</th><th class="num">Current Stock</th><th class="num">Reorder Level</th><th class="num">Deficit</th><th>Urgency</th></tr></thead>
                  <tbody>
                    ${[...critical, ...warning, ...(lowAlerts.notice || [])]
                      .map(
                        (a) => `<tr>
                          <td class="t">${esc(a.item_name)} <span class="mono" style="color:var(--muted)">(${esc(a.item_code)})</span></td>
                          <td>${esc(a.warehouse || "-")}</td>
                          <td class="num">${fmtNum(a.current_stock)} ${esc(a.unit)}</td>
                          <td class="num">${fmtNum(a.reorder_level)} ${esc(a.unit)}</td>
                          <td class="num"><b>${fmtNum(a.deficit)}</b></td>
                          <td><span class="pill ${a.urgency.includes("CRITICAL") ? "p-bad" : a.urgency.includes("WARNING") ? "p-warn" : "p-info"}">${esc(a.urgency)}</span></td>
                        </tr>`
                      )
                      .join("")}
                  </tbody>
                </table>
              </div>
            </div>`
          : ""}
      `;

      $("#btnGenRestock", main)?.addEventListener("click", async () => {
        const btn = $("#btnGenRestock", main);
        btn.disabled = true;
        btn.textContent = "Analyzing low stock...";
        try {
          const res = await callMethod("inventory_app.ai.material_recommender.generate_restock_recommendation");
          if (res.status === "empty") {
            toast(res.message || "No items currently below reorder level.", "good");
            btn.disabled = false;
            btn.textContent = "🛒 Generate AI Restock Plan";
            return;
          }
          toast(`AI created Restock Plan ${res.recommendation_id} (${res.total_items} item(s)) for HITL review!`);
          views["ai-assistant"](main);
        } catch (err) {
          toast(err.message, "bad");
          btn.disabled = false;
          btn.textContent = "🛒 Generate AI Restock Plan";
        }
      });

      $("#aiAgentQueryForm", main)?.addEventListener("submit", async (e) => {
        e.preventDefault();
        const box = $("#aiAgentAnswerBox", main);
        const btn = $("#btnAskAgent", main);
        const query = ($("#aiAgentQueryInput", main)?.value || "").trim();
        const provider = $("#aiAgentProvider", main)?.value || null;
        if (!query) return;
        btn.disabled = true;
        btn.textContent = "Thinking...";
        try {
          const res = await callMethod("inventory_app.ai_provider.ask_ai_agent", { query, provider });
          if (res.status === "error") throw new Error(res.message);
          box.innerHTML = `<div class="banner info"><div><strong>AI Agent (${esc(res.provider)} / ${esc(res.model)}) — Advisory Only</strong><p style="margin:6px 0 0">${esc(res.answer)}</p></div></div>`;
        } catch (err) {
          box.innerHTML = `<div class="banner bad"><div>${esc(err.message || "AI Agent call failed.")}</div></div>`;
        } finally {
          btn.disabled = false;
          btn.textContent = "Ask AI Agent";
        }
      });

      $("#aiPromptForm", main).addEventListener("submit", async (e) => {
        e.preventDefault();
        const btn = $("#btnGenAI", main);
        btn.disabled = true;
        btn.textContent = "Generating AI suggestions...";
        const fd = new FormData(e.target);
        try {
          const created = await createResource("RVTI AI Recommendation", {
            naming_series: "RVTI-AIR-.YYYY.-.####",
            project_type: fd.get("project_type"),
            project_description: fd.get("project_description") || "",
            category_filter: fd.get("category_filter") || "",
            area_sqm: Number(fd.get("area_sqm")) || 0,
            volume_cum: Number(fd.get("volume_cum")) || 0,
            length_m: Number(fd.get("length_m")) || 0,
            status: "Draft",
          });
          const res = await callMethod("inventory_app.ai.material_recommender.suggest_materials", {
            recommendation_id: created.name,
          });
          if (res.domain_warning) {
            toast("Scope is outside RVTI chemical applications — review or reject before approving.", "warn");
          } else if (res.dimension_warning) {
            toast(res.dimension_warning, "warn");
          } else {
            toast(`AI suggested ${res.total_items} materials (${res.generation_time_ms}ms)!`);
          }
          views["ai-assistant"](main);
        } catch (err) {
          toast(err.message, "bad");
          btn.disabled = false;
          btn.textContent = "✨ Generate Project Estimate";
        }
      });

      $$("[data-rec]", main).forEach((el) =>
        el.addEventListener("click", () => selectRec(el.dataset.rec))
      );

      bindReviewHandlers(main);
    }

    function renderReviewPane(doc) {
      if (!doc) {
        return `<div style="padding:24px;color:var(--muted);text-align:center">Select or generate a recommendation to review material lines.</div>`;
      }
      const editable = canHitlAI() && (doc.status === "Pending Review" || doc.status === "Draft");
      const lines = doc.items || [];
      const isRestock = doc.project_type === "Inventory Restock";
      const alertLines = String(doc.low_stock_alerts || "")
        .split("\n")
        .filter((l) => l.trim());
      const infoNotes = alertLines.filter((l) => l.startsWith("ℹ️")).join("\n");
      const stockNotes = alertLines.filter((l) => !l.startsWith("ℹ️")).join("\n");
      const shortageLines = lines.filter((r) => {
        const effQty = Number(r.approved_qty ?? r.suggested_qty ?? 0);
        return effQty > 0 && (isRestock || Number(r.shortage_qty || 0) > 0);
      });
      return `
        <div class="ph" style="margin-bottom:14px">
          <div>
            <h2 style="margin:0;font-size:19px">${esc(doc.name)} — ${esc(doc.project_type)}</h2>
            <p style="margin:4px 0 0;color:var(--muted)">${esc(doc.project_description || "No description provided")} • Confidence: <b>${doc.ai_confidence || 0}%</b></p>
          </div>
          ${statusPill(doc.status)}
        </div>

        ${infoNotes ? `<div class="banner warn">ℹ️ <div><strong>Scope Advisory:</strong><pre style="margin:6px 0 0;white-space:pre-wrap;font-family:inherit">${esc(infoNotes)}</pre></div></div>` : ""}
        ${doc.duplicate_po_warning ? `<div class="banner warn">⚠️ <div><strong>Duplicate PO Warning:</strong><pre style="margin:6px 0 0;white-space:pre-wrap;font-family:inherit">${esc(doc.duplicate_po_details)}</pre></div></div>` : ""}
        ${stockNotes ? `<div class="banner bad">🔴 <div><strong>Low Stock Warnings:</strong><pre style="margin:6px 0 0;white-space:pre-wrap;font-family:inherit">${esc(stockNotes)}</pre></div></div>` : ""}

        <div class="g g3" style="margin-bottom:16px">
          <div class="card" style="padding:12px"><div class="kpi"><span class="l">Total Estimated Cost</span><span class="v" style="font-size:20px">${money(doc.total_estimated_cost || 0)}</span></div></div>
          <div class="card" style="padding:12px"><div class="kpi"><span class="l">Items Sufficient</span><span class="v" style="font-size:20px;color:var(--good)">${doc.items_in_stock || 0}</span></div></div>
          <div class="card" style="padding:12px"><div class="kpi"><span class="l">Items With Shortage</span><span class="v" style="font-size:20px;color:var(--bad)">${doc.items_shortage || 0}</span></div></div>
        </div>

        <div class="tw" style="margin-bottom:16px">
          <table>
            <thead>
              <tr>
                <th>Item</th>
                <th class="num">AI Qty</th>
                <th class="num">Approved Qty</th>
                <th class="num">On Hand</th>
                <th>Stock Status</th>
                <th class="num">Est. Cost</th>
              </tr>
            </thead>
            <tbody>
              ${lines.length
                ? lines
                    .map(
                      (row, idx) => {
                        const effQty = Number(row.approved_qty ?? row.suggested_qty ?? 0);
                        return `<tr>
                        <td class="t">${esc(row.item_name || row.item)}<br><small style="color:var(--muted);font-weight:400">${esc(row.item)} • ${esc(row.source || "AI Suggested")}</small></td>
                        <td class="num">${fmtNum(row.suggested_qty)} ${esc(row.unit)}</td>
                        <td class="num">
                          ${editable
                            ? `<div style="display:inline-flex;gap:6px;align-items:center;justify-content:flex-end">
                                <input type="number" step="0.1" min="0" class="qty-input" data-edit-qty="${idx + 1}" value="${effQty}">
                                ${effQty > 0 ? `<button type="button" class="btn sm" data-skip-qty="${idx + 1}" title="Skip this line (set qty to 0)">Skip</button>` : `<span class="pill p-info">Skipped</span>`}
                               </div>`
                            : `<b>${fmtNum(effQty)}</b>`}
                        </td>
                        <td class="num">${fmtNum(row.current_stock)} ${esc(row.unit)}</td>
                        <td>${effQty === 0 ? `<span class="pill p-info">Skipped</span>` : `${statusPill(row.stock_status)}${row.shortage_qty > 0 ? `<br><small style="color:var(--bad)">Short: ${fmtNum(row.shortage_qty)}</small>` : ""}`}</td>
                        <td class="num">${money(row.estimated_cost || 0)}</td>
                      </tr>`;
                      }
                    )
                    .join("")
                : `<tr><td colspan="6" style="text-align:center;color:var(--muted)">No matching catalog items found for this project type.</td></tr>`}
            </tbody>
          </table>
        </div>

        ${canHitlAI() && doc.status === "Pending Review" && lines.length
          ? `<div class="row" style="justify-content:flex-end">
              <button type="button" class="btn danger" id="btnRejectRec">❌ Reject</button>
              <button type="button" class="btn good" id="btnApproveRec">${isRestock ? "✅ Approve Restock Plan" : "✅ Approve &amp; Allocate Stock"}</button>
            </div>`
          : doc.reviewed_by
          ? `<div class="banner good" style="justify-content:space-between;align-items:center">
              <div>✅ Reviewed by <b>${esc(doc.reviewed_by)}</b> — ${esc(doc.review_remarks || doc.status)}</div>
              ${canPurchasing() && (doc.status === "Approved" || doc.status === "Partially Approved") && shortageLines.length
                ? `<button type="button" class="btn sm pri" id="btnPoFromRec">📝 Create Draft PO (${shortageLines.length} item${shortageLines.length > 1 ? "s" : ""})</button>`
                : ""}
            </div>`
          : ""}
      `;
    }

    function bindReviewHandlers(root) {
      if (!activeDoc) return;
      $$("[data-edit-qty]", root).forEach((inp) => {
        inp.addEventListener("change", async () => {
          const val = Math.max(0, Number(inp.value) || 0);
          try {
            await callMethod("inventory_app.ai.hitl_controller.update_recommendation_item", {
              recommendation_id: activeDoc.name,
              item_idx: Number(inp.dataset.editQty),
              approved_qty: val,
            });
            toast(val === 0 ? "Item skipped for this approval (qty = 0)." : "Quantity updated (marked User Edited).");
            await selectRec(activeDoc.name);
          } catch (err) {
            toast(err.message, "bad");
          }
        });
      });

      $$("[data-skip-qty]", root).forEach((btn) => {
        btn.addEventListener("click", async () => {
          try {
            await callMethod("inventory_app.ai.hitl_controller.update_recommendation_item", {
              recommendation_id: activeDoc.name,
              item_idx: Number(btn.dataset.skipQty),
              approved_qty: 0,
            });
            toast("Item skipped (qty = 0).");
            await selectRec(activeDoc.name);
          } catch (err) {
            toast(err.message, "bad");
          }
        });
      });

      $("#btnPoFromRec", root)?.addEventListener("click", () => {
        const isRestock = activeDoc.project_type === "Inventory Restock";
        pendingPoPrefill = (activeDoc.items || [])
          .filter((r) => {
            const effQty = Number(r.approved_qty ?? r.suggested_qty ?? 0);
            return effQty > 0 && (isRestock || Number(r.shortage_qty || 0) > 0);
          })
          .map((r) => {
            const effQty = Number(r.approved_qty ?? r.suggested_qty ?? 0);
            return {
              item: r.item,
              qty: isRestock ? effQty : r.shortage_qty,
              rate: r.unit_price || 0,
            };
          });
        if (location.hash === "#suppliers") navigate();
        else location.hash = "#suppliers";
      });

      $("#btnApproveRec", root)?.addEventListener("click", async () => {
        const isRestock = activeDoc.project_type === "Inventory Restock";
        const msg = isRestock
          ? `Approve restock plan ${activeDoc.name}? Approved quantities will be queued for Draft Purchase Order.`
          : `Approve ${activeDoc.name}? Available stock will be allocated into a draft Stock Entry, and shortages flagged for Purchase Order.`;
        if (!confirm(msg)) return;
        try {
          const res = await callMethod("inventory_app.ai.hitl_controller.approve_recommendation", {
            recommendation_id: activeDoc.name,
            reviewer_remarks: "Approved via RVTI Portal",
          });
          const seNote = res.stock_entry ? ` Draft Stock Entry: ${res.stock_entry}.` : "";
          toast((res.message || "Recommendation approved!") + seNote);
          views["ai-assistant"](main);
        } catch (err) {
          toast(err.message, "bad");
        }
      });

      $("#btnRejectRec", root)?.addEventListener("click", async () => {
        const reason = prompt("Enter reason for rejecting this AI recommendation:", "Revised project requirements");
        if (reason === null) return;
        try {
          await callMethod("inventory_app.ai.hitl_controller.reject_recommendation", {
            recommendation_id: activeDoc.name,
            reason,
          });
          toast("Recommendation rejected.", "warn");
          views["ai-assistant"](main);
        } catch (err) {
          toast(err.message, "bad");
        }
      });
    }

    paint();
  };

  /* 8. USER ROLES & RBAC (UC-01) */
  views.users = async function (main) {
    const res = (await api("GET", "/api/method/inventory_app.auth.get_rvti_users")).message || {};
    const users = res.users || [];
    const roleList = res.all_roles || ["Head of Purchasing", "Warehousing Officer", "Head of Sales", "Head of Accounting"];
    const currentUser = res.current_user || BOOT.currentUser;
    const isAdmin = Boolean(res.is_admin || BOOT.isAdmin);
    let filterRole = "ALL";
    let searchQ = "";

    const pillCls = { "Head of Purchasing": "p-good", "Warehousing Officer": "p-info", "Head of Sales": "p-warn", "Head of Accounting": "p-mute" };
    const rolePill = (r) => `<span class="pill ${pillCls[r] || "p-bad"}">${esc(r || "Unassigned")}</span>`;

    const total = users.length;
    const hop = users.filter((u) => (u.roles || []).includes("Head of Purchasing")).length;
    const unassigned = users.filter((u) => !(u.roles || []).length).length;
    const dept = total - hop - unassigned;

    main.innerHTML = `
      <div class="ph">
        <div>
          <h1>User Roles &amp; Access Control</h1>
          <p>Manage RVTI accounts and assign one of the 4 official roles (UC-01).</p>
        </div>
        ${isAdmin ? `<button type="button" class="btn pri" id="btnOpenAddUser">+ Add User</button>` : ""}
      </div>

      <div class="g g4">
        <div class="card kpi"><span>Total Users</span><strong>${total}</strong></div>
        <div class="card kpi"><span>Head of Purchasing</span><strong>${hop}</strong></div>
        <div class="card kpi"><span>Department Users</span><strong>${dept}</strong></div>
        <div class="card kpi"><span>Unassigned</span><strong>${unassigned}</strong></div>
      </div>

      <div class="card">
        <div class="row" style="gap:8px;flex-wrap:wrap;margin-bottom:12px">
          <button type="button" class="btn sm pri" data-role-filter="ALL">All</button>
          ${roleList.map((r) => `<button type="button" class="btn sm" data-role-filter="${esc(r)}">${esc(r)}</button>`).join("")}
          <button type="button" class="btn sm" data-role-filter="__NONE__">Unassigned</button>
          <input type="search" id="userRoleSearch" placeholder="Search name or email..." style="margin-left:auto;min-width:200px" />
        </div>
        <div class="tw">
          <table>
            <thead><tr><th>User</th><th>Email</th><th>Role</th>${isAdmin ? "<th>Manage</th>" : ""}</tr></thead>
            <tbody id="rvtiUsersTbody"></tbody>
          </table>
        </div>
      </div>
    `;

    function renderRows() {
      const tbody = $("#rvtiUsersTbody", main);
      const q = searchQ.toLowerCase();
      const rows = users.filter((u) => {
        const roles = u.roles || [];
        if (filterRole === "__NONE__" && roles.length) return false;
        if (filterRole !== "ALL" && filterRole !== "__NONE__" && !roles.includes(filterRole)) return false;
        return !q || `${u.full_name || ""} ${u.name}`.toLowerCase().includes(q);
      });
      if (!rows.length) {
        tbody.innerHTML = `<tr><td colspan="4" style="text-align:center;color:var(--muted);padding:20px">No users found.</td></tr>`;
        return;
      }
      tbody.innerHTML = rows.map((u) => {
        const role = (u.roles || [])[0] || "";
        const self = u.name === currentUser;
        return `<tr>
          <td class="t">${esc(u.full_name || u.first_name || u.name)}${self ? ' <span class="pill p-info">You</span>' : ""}</td>
          <td class="mono">${esc(u.name)}</td>
          <td>${rolePill(role)}</td>
          ${isAdmin ? `<td><div class="row" style="gap:6px">
            <select data-role-select="${esc(u.name)}" ${self ? "disabled" : ""}>
              <option value="None" ${!role ? "selected" : ""}>Unassigned</option>
              ${roleList.map((r) => `<option value="${esc(r)}" ${r === role ? "selected" : ""}>${esc(r)}</option>`).join("")}
            </select>
            <button type="button" class="btn sm" data-save-role="${esc(u.name)}" ${self ? "disabled" : ""}>Apply</button>
            <button type="button" class="btn sm" data-del-user="${esc(u.name)}" ${self ? "disabled" : ""}>Delete</button>
          </div></td>` : ""}
        </tr>`;
      }).join("");

      $$("[data-save-role]", tbody).forEach((btn) => btn.addEventListener("click", async () => {
        const email = btn.dataset.saveRole;
        const sel = $$("[data-role-select]", tbody).find((s) => s.dataset.roleSelect === email);
        btn.disabled = true;
        try {
          const out = await callMethod("inventory_app.auth.set_user_role", { email, role: sel ? sel.value : "None" });
          toast(out.message || "Role updated.");
          views.users(main);
        } catch (err) { toast(err.message, "bad"); btn.disabled = false; }
      }));

      $$("[data-del-user]", tbody).forEach((btn) => btn.addEventListener("click", async () => {
        const email = btn.dataset.delUser;
        if (!confirm(`Delete ${email}? This frees the email for re-registration.`)) return;
        btn.disabled = true;
        try {
          const out = await callMethod("inventory_app.auth.delete_user", { email });
          toast(out.message || "User deleted.", "warn");
          views.users(main);
        } catch (err) { toast(err.message, "bad"); btn.disabled = false; }
      }));
    }

    $$("[data-role-filter]", main).forEach((btn) => btn.addEventListener("click", () => {
      filterRole = btn.dataset.roleFilter;
      $$("[data-role-filter]", main).forEach((b) => b.classList.toggle("pri", b === btn));
      renderRows();
    }));
    $("#userRoleSearch", main)?.addEventListener("input", (e) => { searchQ = e.target.value || ""; renderRows(); });

    $("#btnOpenAddUser", main)?.addEventListener("click", () => {
      openModal("Add RVTI User", `<form id="rvtiAddUserForm" class="form">
          <div class="field"><label>Full Name *</label><input name="full_name" required /></div>
          <div class="field"><label>Email *</label><input type="email" name="email" required /></div>
          <div class="field"><label>Password *</label><input type="password" name="password" required minlength="6" /></div>
          <div class="field"><label>Role</label><select name="role">
            <option value="">Unassigned</option>
            ${roleList.map((r) => `<option value="${esc(r)}">${esc(r)}</option>`).join("")}
          </select></div>
          <div class="field full"><button type="submit" class="btn pri">Create Account</button></div>
        </form>`, (body) => {
        $("#rvtiAddUserForm", body).addEventListener("submit", async (e) => {
          e.preventDefault();
          const fd = new FormData(e.target);
          try {
            const out = await callMethod("inventory_app.auth.register_user", {
              full_name: fd.get("full_name"), email: fd.get("email"), password: fd.get("password"), role: fd.get("role") || "",
            });
            toast(out.message || "User created.");
            closeModal();
            views.users(main);
          } catch (err) { toast(err.message, "bad"); }
        });
      });
    });

    renderRows();
  };

  /* 9. SETTINGS */
  views.settings = async function (main) {
    const isDark = rootEl.dataset.theme === "dark";
    main.innerHTML = `
      <div class="ph">
        <div>
          <h1>Account &amp; System Settings</h1>
          <p>Session preferences, RBAC profile, and administration shortcuts.</p>
        </div>
      </div>

      <div class="g g2">
        <div class="card">
          <h2>Active User Session</h2>
          <dl class="facts">
            <div><dt>Full Name</dt><dd>${esc(BOOT.userFullname)}</dd></div>
            <div><dt>Email / ID</dt><dd class="mono">${esc(BOOT.currentUser)}</dd></div>
            <div><dt>Assigned Roles</dt><dd>${(BOOT.userRoles || []).map((r) => statusPill(r)).join(" ") || "None"}</dd></div>
            <div><dt>Session Timeout</dt><dd>15 minutes idle expiry</dd></div>
          </dl>
          <div class="row" style="margin-top:18px">
            ${canTab("users") ? `<a href="#users" class="btn pri">Manage Users &amp; Roles</a>` : ""}
            ${canTab("users") ? `<a href="/app/rvti-inventory" class="btn">Open Frappe Desk</a>` : ""}
          </div>
        </div>

        <div class="card">
          <h2>Appearance</h2>
          <p style="color:var(--muted);margin-bottom:14px">Switch between light mode and dark mode across the RVTI portal.</p>
          <button type="button" class="btn pri" id="btnToggleThemeSetting">
            Switch to ${isDark ? "Light" : "Dark"} Theme
          </button>
        </div>
      </div>
    `;

    $("#btnToggleThemeSetting", main)?.addEventListener("click", () => {
      const next = rootEl.dataset.theme === "dark" ? "light" : "dark";
      rootEl.dataset.theme = next;
      try { localStorage.setItem(themeKey, next); } catch (e) {}
      views.settings(main);
    });
  };

  /* ── Document Scanner Modal (Editable Unapproved Draft) ────────── */
  function openDocumentScanModal() {
    openModal(
      "Scan Uploaded Document → Editable Draft",
      `<form id="rvtiScanForm" class="form">
        <p style="margin:0 0 10px;color:var(--muted);font-size:13px">Upload a PDF, image, or text document (or paste extracted text). Extracted fields open as an <b>unapproved, editable draft</b> for human review.</p>
        <div class="field">
          <label>Document Type</label>
          <select id="scanDocType">
            <option value="purchase_order">Purchase Order</option>
            <option value="grn">Goods Received Note (GRN)</option>
            <option value="sales_invoice">Sales Invoice</option>
            <option value="delivery_receipt">Delivery Receipt</option>
            <option value="incident_report">Incident Report</option>
          </select>
        </div>
        <div class="field">
          <label>Upload File (.pdf, .png, .jpg, .txt, .csv)</label>
          <input type="file" id="scanFileInput" accept=".pdf,.png,.jpg,.jpeg,.webp,.txt,.csv" />
        </div>
        <div class="field full">
          <label>Or Paste Document Text</label>
          <textarea id="scanTextInput" rows="5" placeholder="Paste form text if scanning an unsearchable image/PDF..."></textarea>
        </div>
        <div class="modal-foot full">
          <button type="button" class="btn" id="scanCancelBtn">Cancel</button>
          <button type="submit" class="btn pri" id="scanSubmitBtn">Scan &amp; Auto-Fill Draft</button>
        </div>
      </form>
      <div id="scanDraftEditor" style="margin-top:14px"></div>`,
      (body) => {
        $("#scanCancelBtn", body)?.addEventListener("click", closeModal);
        $("#rvtiScanForm", body)?.addEventListener("submit", async (e) => {
          e.preventDefault();
          const btn = $("#scanSubmitBtn", body);
          const editor = $("#scanDraftEditor", body);
          const fileEl = $("#scanFileInput", body);
          const rawText = ($("#scanTextInput", body)?.value || "").trim();
          const docType = $("#scanDocType", body)?.value || "purchase_order";
          const file = fileEl?.files && fileEl.files[0];
          let contentBase64 = "";
          let fileName = file ? file.name : "";
          if (file && !rawText) {
            contentBase64 = await new Promise((resolve, reject) => {
              const reader = new FileReader();
              reader.onload = () => resolve(String(reader.result || ""));
              reader.onerror = () => reject(new Error("Could not read file."));
              reader.readAsDataURL(file);
            });
          }
          if (!rawText && !contentBase64) {
            toast("Select a file or paste text first.", "warn");
            return;
          }
          btn.disabled = true;
          btn.textContent = "Scanning...";
          try {
            const draft = await callMethod("inventory_app.document_scanner.scan_document_to_draft", {
              doc_type: docType,
              raw_text: rawText,
              content_base64: contentBase64,
              file_name: fileName,
            });
            if (draft.status === "error") throw new Error(draft.message);
            const fields = draft.fields || {};
            const scalarInputs = Object.entries(fields)
              .filter(([k]) => k !== "lines")
              .map(
                ([k, v]) => `<div class="field"><label>${esc(k)}</label><input class="scan-edit-field" data-key="${esc(k)}" value="${esc(v == null ? "" : v)}" /></div>`
              )
              .join("");
            const linesPreview = Array.isArray(fields.lines) && fields.lines.length
              ? `<div class="field full"><label>Extracted Line Items (JSON, Editable)</label><textarea id="scanEditLines" rows="4">${esc(JSON.stringify(fields.lines, null, 2))}</textarea></div>`
              : "";
            editor.innerHTML = `
              <div class="banner info"><div><strong>Draft Ready (Unapproved — Editable)</strong> &middot; Method: ${esc(draft.extraction_method)} &middot; Status: <b>${esc(draft.status)}</b></div></div>
              <div class="form" style="margin-top:10px">
                ${scalarInputs}
                ${linesPreview}
              </div>
              <div class="modal-foot">
                <button type="button" class="btn pri" id="scanSaveDraftNotice">Confirm Edits (Keep Draft)</button>
              </div>`;
            $("#scanSaveDraftNotice", editor)?.addEventListener("click", () => {
              toast("Edited draft validated (remains unapproved until submitted in workflow).", "good");
              closeModal();
            });
          } catch (err) {
            editor.innerHTML = `<div class="banner bad"><div>${esc(err.message || "Scan failed.")}</div></div>`;
          } finally {
            btn.disabled = false;
            btn.textContent = "Scan & Auto-Fill Draft";
          }
        });
      },
      { wide: true }
    );
  }

  /* ── 6B. REPORTS & ANALYTICS (UC-06: 3.2.6.1 - 3.2.6.3) ────────── */
  views.reports = async function (main) {
    const canSee = (roles) => hasRole(...roles);
    const REPORT_DEFS = {
      stock: {
        label: "Stock Levels Report",
        roles: ["Head of Purchasing", "Warehousing Officer", "Head of Sales", "Head of Accounting"],
        filters: ["category", "search"],
        cols: [
          { key: "item_code", label: "Code", req: true },
          { key: "item_name", label: "Item Name", req: true },
          { key: "category", label: "Category", req: true },
          { key: "unit", label: "Unit", req: true },
          { key: "current_stock", label: "On Hand", num: true, req: true },
          { key: "reorder_level", label: "Reorder Level", num: true, req: true },
          { key: "unit_price", label: "Unit Price", num: true, fmt: "money", req: true },
          { key: "total_inventory_value", label: "Stock Value", num: true, fmt: "money" },
          { key: "status", label: "Status", req: true },
        ],
      },
      val: {
        label: "PAS 2 Inventory Valuation (LCNRV)",
        roles: ["Head of Purchasing", "Head of Accounting", "Warehousing Officer"],
        filters: ["category", "search"],
        cols: [
          { key: "item_code", label: "Code", req: true },
          { key: "item_name", label: "Item Name", req: true },
          { key: "category", label: "Category", req: true },
          { key: "current_stock", label: "On Hand", num: true, req: true },
          { key: "unit_cost", label: "Moving Avg Cost", num: true, fmt: "money", req: true },
          { key: "selling_price", label: "Selling Price", num: true, fmt: "money", req: true },
          { key: "unit_nrv", label: "NRV", num: true, fmt: "money", req: true },
          { key: "basis", label: "Valuation Basis", req: true },
          { key: "carrying_amount", label: "Carrying Amount", num: true, fmt: "money", req: true },
          { key: "write_down_loss", label: "Write-Down", num: true, fmt: "money" },
        ],
      },
      low: {
        label: "Low Stock & Reorder Shortfalls",
        roles: ["Head of Purchasing", "Warehousing Officer"],
        filters: ["category", "search"],
        cols: [
          { key: "item_code", label: "Code", req: true },
          { key: "item_name", label: "Item Name", req: true },
          { key: "category", label: "Category", req: true },
          { key: "current_stock", label: "On Hand", num: true, req: true },
          { key: "reorder_level", label: "Reorder Level", num: true, req: true },
          { key: "shortage", label: "Short By", num: true, req: true },
          { key: "status", label: "Status", req: true },
        ],
      },
      slow: {
        label: "Non-Moving & Slow-Moving Inventory",
        roles: ["Head of Purchasing", "Head of Accounting", "Warehousing Officer"],
        filters: ["category", "search"],
        cols: [
          { key: "item_code", label: "Code", req: true },
          { key: "item_name", label: "Item Name", req: true },
          { key: "category", label: "Category", req: true },
          { key: "current_stock", label: "On Hand", num: true, req: true },
          { key: "units_sold_window", label: "Sold (60d)", num: true, req: true },
          { key: "last_sale_date", label: "Last Sale", req: true },
          { key: "movement_status", label: "Movement Status", req: true },
          { key: "carrying_amount", label: "Carrying Amount", num: true, fmt: "money", req: true },
        ],
      },
      forecast: {
        label: "AI Demand Forecast & Stockout Risk",
        roles: ["Head of Purchasing", "Head of Accounting", "Warehousing Officer"],
        filters: ["category", "forecast", "search"],
        cols: [
          { key: "item_code", label: "Code", req: true },
          { key: "item_name", label: "Item Name", req: true },
          { key: "current_stock", label: "On Hand", num: true, req: true },
          { key: "avg_daily_demand", label: "Avg Daily Demand", num: true, req: true },
          { key: "forecasted_demand", label: "Forecasted Demand", num: true, req: true },
          { key: "days_until_stockout", label: "Days to Stockout", num: true },
          { key: "recommended_order_qty", label: "Suggested Order", num: true, req: true },
          { key: "method_used", label: "Method", req: true },
          { key: "confidence", label: "Confidence", req: true },
        ],
      },
      po: {
        label: "Purchase Orders Report",
        roles: ["Head of Purchasing", "Head of Accounting"],
        filters: ["date", "status", "search"],
        statuses: ["Draft", "Pending Approval", "Issued", "Completed", "Rejected"],
        cols: [
          { key: "name", label: "PO #", req: true },
          { key: "order_date", label: "Order Date", req: true },
          { key: "supplier", label: "Supplier", req: true },
          { key: "status", label: "Status", req: true },
          { key: "total_amount", label: "Total Amount", num: true, fmt: "money", req: true },
        ],
      },
      grn: {
        label: "Goods Received Notes (GRN) Report",
        roles: ["Head of Purchasing", "Head of Accounting", "Warehousing Officer"],
        filters: ["date", "status", "search"],
        statuses: ["Draft", "Pending Sign-off", "Acknowledged"],
        cols: [
          { key: "name", label: "GRN #", req: true },
          { key: "purchase_order", label: "PO #", req: true },
          { key: "received_date", label: "Received Date", req: true },
          { key: "status", label: "Status", req: true },
          { key: "discrepancy_summary", label: "Discrepancy Summary" },
        ],
      },
      sales: {
        label: "Sales Invoices Report",
        roles: ["Head of Purchasing", "Head of Sales", "Head of Accounting"],
        filters: ["date", "status", "search"],
        statuses: ["Draft", "Issued"],
        cols: [
          { key: "name", label: "Invoice #", req: true },
          { key: "posting_date", label: "Date", req: true },
          { key: "customer", label: "Customer", req: true },
          { key: "status", label: "Status", req: true },
          { key: "total_amount", label: "Total Amount", num: true, fmt: "money", req: true },
        ],
      },
    };

    const allowedKeys = Object.keys(REPORT_DEFS).filter((k) => canSee(REPORT_DEFS[k].roles));
    if (!allowedKeys.length) {
      main.innerHTML = `<div class="banner bad"><div>No report permissions assigned to your account.</div></div>`;
      return;
    }

    const st = {
      type: allowedKeys[0],
      category: "",
      from: "",
      to: "",
      status: "",
      search: "",
      method: "auto",
      horizon: 30,
      drillDim: "category",
      drillKey: "",
    };
    let compiled = null;

    async function loadDataset() {
      const t = st.type;
      if (t === "stock" || t === "low") {
        const res = await callMethod("inventory_app.inventory_service.get_inventory_items");
        let rows = res.items || [];
        if (t === "low") {
          rows = rows
            .filter((i) => Number(i.current_stock || 0) <= Number(i.reorder_level || 0))
            .map((i) => ({ ...i, shortage: Math.max(0, Number(i.reorder_level || 0) - Number(i.current_stock || 0)) }));
        }
        return rows.filter((r) => !st.category || r.category === st.category);
      }
      if (t === "val") {
        const res = await callMethod("inventory_app.stock_utils.get_pas2_valuation_report", { category: st.category || null });
        return (res && res.items) || [];
      }
      if (t === "slow") {
        const res = await callMethod("inventory_app.analytics_service.get_slow_non_moving_items", { category: st.category || null });
        return (res && res.items) || [];
      }
      if (t === "forecast") {
        const res = await callMethod("inventory_app.analytics_service.get_demand_forecast", {
          horizon_days: Number(st.horizon) || 30,
          method: st.method || "auto",
        });
        let rows = (res && res.forecasts) || [];
        if (st.category) rows = rows.filter((r) => r.category === st.category);
        return rows;
      }
      if (t === "po") {
        return listResource("RVTI Purchase Order", ["name", "order_date", "supplier", "status", "total_amount"]);
      }
      if (t === "grn") {
        return listResource("RVTI Goods Received Note", ["name", "purchase_order", "received_date", "status", "discrepancy_summary"]);
      }
      if (t === "sales") {
        return listResource("RVTI Sales Invoice", ["name", "posting_date", "customer", "status", "total_amount"]);
      }
      return [];
    }

    function applyFilters(rows) {
      const q = (st.search || $("#globalSearch")?.value || "").toLowerCase().trim();
      return rows.filter((r) => {
        const dt = String(r.order_date || r.received_date || r.posting_date || "");
        if (st.from && dt && dt < st.from) return false;
        if (st.to && dt && dt > st.to) return false;
        if (st.status && r.status !== st.status) return false;
        if (q && !JSON.stringify(r).toLowerCase().includes(q)) return false;
        return true;
      });
    }

    function findMissingData(rows, def) {
      const requiredCols = def.cols.filter((c) => c.req);
      const bad = [];
      rows.forEach((r) => {
        const missing = requiredCols
          .filter((c) => {
            const val = r[c.key];
            if (val === undefined || val === null || val === "") return true;
            if (c.num && Number.isNaN(Number(val))) return true;
            return false;
          })
          .map((c) => c.label);
        if (missing.length) {
          bad.push({ id: r.item_code || r.name || "Unknown", missing });
        }
      });
      return bad;
    }

    function buildInsights(rows) {
      if (!rows.length) return [];
      const notes = [];
      if (st.type === "val") {
        const carry = rows.reduce((s, r) => s + Number(r.carrying_amount || 0), 0);
        const wd = rows.reduce((s, r) => s + Number(r.write_down_loss || 0), 0);
        const impaired = rows.filter((r) => Number(r.write_down_loss || 0) > 0).length;
        notes.push(`PAS 2 Total Carrying Amount: ${money(carry)}.`);
        notes.push(impaired ? `Impairment Alert: ${impaired} item(s) written down by ${money(wd)} (NRV < Cost).` : "All items carried at Moving Average Cost (NRV exceeds cost).");
      } else if (st.type === "slow") {
        const nm = rows.filter((r) => r.movement_status === "Non-Moving");
        const sm = rows.filter((r) => r.movement_status === "Slow-Moving");
        const tied = [...nm, ...sm].reduce((s, r) => s + Number(r.carrying_amount || 0), 0);
        notes.push(`${nm.length} non-moving and ${sm.length} slow-moving SKU(s) tying up ${money(tied)} in carrying value.`);
      } else if (st.type === "forecast") {
        const urgent = rows.filter((r) => r.days_until_stockout != null && Number(r.days_until_stockout) <= 14);
        const totalSuggested = rows.reduce((s, r) => s + Number(r.recommended_order_qty || 0), 0);
        notes.push(`${urgent.length} SKU(s) projected to stock out within 14 days. Total advisory replenishment: ${fmtNum(totalSuggested)} units.`);
      } else if (st.type === "low") {
        notes.push(`${rows.length} SKU(s) at or below reorder threshold requiring HITL PO review.`);
      } else if (st.type === "sales") {
        const tot = rows.reduce((s, r) => s + Number(r.total_amount || 0), 0);
        notes.push(`${rows.length} invoice(s) totalling ${money(tot)} (avg ${money(tot / rows.length)}).`);
      } else if (st.type === "po") {
        const tot = rows.reduce((s, r) => s + Number(r.total_amount || 0), 0);
        notes.push(`${rows.length} purchase order(s) totalling ${money(tot)}.`);
      } else if (st.type === "stock") {
        const low = rows.filter((r) => Number(r.current_stock || 0) <= Number(r.reorder_level || 0)).length;
        notes.push(`${rows.length} catalog item(s); ${low} currently at or below reorder level.`);
      }
      return notes;
    }

    function fmtCell(c, row) {
      const val = row[c.key];
      if (val === undefined || val === null || val === "") return "-";
      if (c.fmt === "money") return money(val);
      if (c.num) return fmtNum(val);
      return esc(val);
    }

    async function renderReportOutput() {
      const out = $("#reportOutput", main);
      if (!out) return;
      out.innerHTML = `<div class="card" style="text-align:center;padding:28px;color:var(--muted)">Compiling report...</div>`;
      try {
        const def = REPORT_DEFS[st.type];
        const raw = await loadDataset();
        const rows = applyFilters(raw);

        // UC-06 3.2.6.2: Block partial reports when required data is missing
        const bad = findMissingData(rows, def);
        if (bad.length) {
          compiled = null;
          const details = bad.slice(0, 5).map((b) => `${esc(b.id)} (missing: ${esc(b.missing.join(", "))})`).join("; ");
          out.innerHTML = `
            <div class="banner bad">
              <div>
                <strong>Partial Report Blocked (Missing Data)</strong>
                <p style="margin:6px 0 0">${bad.length} record(s) are missing required report fields: ${details}${bad.length > 5 ? "; ..." : ""}. Complete those records first, then regenerate the report.</p>
              </div>
            </div>`;
          return;
        }

        compiled = { def, rows };
        const insights = buildInsights(rows);
        const tableHtml = `
          <table>
            <thead><tr>${def.cols.map((c) => `<th data-sort class="${c.num ? "num" : ""}">${esc(c.label)}</th>`).join("")}</tr></thead>
            <tbody>
              ${rows.length
                ? rows.map((r) => `<tr>${def.cols.map((c) => `<td class="${c.num ? "num" : ""}">${fmtCell(c, r)}</td>`).join("")}</tr>`).join("")
                : `<tr><td colspan="${def.cols.length}" style="text-align:center;color:var(--muted)">No matching records for the selected filters.</td></tr>`}
            </tbody>
          </table>`;

        out.innerHTML = `
          ${insights.length ? `<div class="banner info" style="margin-bottom:14px"><div><strong>🤖 AI Analytics &amp; Insights (Advisory)</strong><ul style="margin:6px 0 0 18px">${insights.map((n) => `<li>${esc(n)}</li>`).join("")}</ul></div></div>` : ""}
          <div class="card">
            <div class="ph" style="margin-bottom:12px">
              <div>
                <h2 style="margin:0">${esc(def.label)}</h2>
                <span style="color:var(--muted);font-size:12.5px">${rows.length} compiled row(s)</span>
              </div>
              <div class="row no-print">
                <button type="button" class="btn sm" id="btnRptXls" ${rows.length ? "" : "disabled"}>⬇ Export Excel (.xls)</button>
                <button type="button" class="btn sm" id="btnRptCsv" ${rows.length ? "" : "disabled"}>⬇ Export CSV</button>
                <button type="button" class="btn sm pri" id="btnRptPdf" ${rows.length ? "" : "disabled"}>🖨 Export / Print PDF</button>
              </div>
            </div>
            <div class="tw">${tableHtml}</div>
          </div>`;

        $("#btnRptXls", out)?.addEventListener("click", () => {
          if (!compiled || !compiled.rows.length) return;
          const xls = `<html xmlns:x="urn:schemas-microsoft-com:office:excel"><head><meta charset="utf-8"><style>table{border-collapse:collapse}th,td{border:1px solid #333;padding:4px 6px}</style></head><body><h2>${esc(def.label)}</h2>${tableHtml}</body></html>`;
          downloadFile(`RVTI_${st.type}_${todayStr()}.xls`, "application/vnd.ms-excel", xls);
          toast(`${def.label} exported to Excel.`);
        });

        $("#btnRptCsv", out)?.addEventListener("click", () => {
          if (!compiled || !compiled.rows.length) return;
          const headers = def.cols.map((c) => `"${c.label.replace(/"/g, '""')}"`).join(",");
          const csvRows = rows.map((r) => def.cols.map((c) => `"${String(r[c.key] ?? "").replace(/"/g, '""')}"`).join(","));
          downloadFile(`RVTI_${st.type}_${todayStr()}.csv`, "text/csv;charset=utf-8;", [headers, ...csvRows].join("\n"));
          toast(`${def.label} CSV exported.`);
        });

        $("#btnRptPdf", out)?.addEventListener("click", () => {
          if (!compiled || !compiled.rows.length) return;
          const headerHtml = `<div style="margin-bottom:12px"><h2>${esc(RVTI_COMPANY.name)}</h2><div><strong>${esc(def.label)}</strong> &mdash; Generated ${esc(todayStr())}</div></div>`;
          printHtml(`RVTI_${st.type}_${todayStr()}`, headerHtml + tableHtml, { landscape: true });
        });

        bindSortableTables(out);
      } catch (err) {
        out.innerHTML = `<div class="banner bad"><div>${esc(err.message || "Could not compile report.")}</div></div>`;
      }
    }

    async function renderDrillDownPanel() {
      const box = $("#drillDownOut", main);
      if (!box) return;
      if (!canTab("analytics")) {
        box.innerHTML = "";
        return;
      }
      box.innerHTML = `<p style="color:var(--muted)">Loading drill-down...</p>`;
      try {
        const res = await callMethod("inventory_app.analytics_service.get_drill_down", {
          dimension: st.drillDim,
          key: st.drillKey || null,
          date_from: st.from || null,
          date_to: st.to || null,
        });
        if (res.status === "error") throw new Error(res.message);
        const rows = res.rows || res.movements || res.items || res.transactions || res.receipts || [];
        if (!rows.length) {
          box.innerHTML = `<p style="color:var(--muted)">No drill-down records found for <b>${esc(st.drillDim)}</b>${st.drillKey ? ` (${esc(st.drillKey)})` : ""}.</p>`;
          return;
        }
        const cols = Object.keys(rows[0]).slice(0, 7);
        box.innerHTML = `
          <div class="tw" style="margin-top:8px">
            <table>
              <thead><tr>${cols.map((c) => `<th>${esc(c)}</th>`).join("")}</tr></thead>
              <tbody>${rows.slice(0, 25).map((r) => `<tr>${cols.map((c) => `<td>${esc(r[c] ?? "-")}</td>`).join("")}</tr>`).join("")}</tbody>
            </table>
          </div>`;
      } catch (err) {
        box.innerHTML = `<div class="banner bad"><div>${esc(err.message || "Drill-down failed.")}</div></div>`;
      }
    }

    function paintShell() {
      const def = REPORT_DEFS[st.type];
      const hasF = (f) => def.filters.includes(f);
      main.innerHTML = `
        <div class="ph">
          <div>
            <h1>Reports &amp; AI Analytics</h1>
            <p>Compile role-scoped RVTI reports with filters, missing-data validation, AI analytics, drill-downs, and Excel/PDF export.</p>
          </div>
        </div>

        <div class="card">
          <div class="form">
            <div class="field">
              <label>Report Type</label>
              <select id="rptType">${allowedKeys.map((k) => `<option value="${esc(k)}" ${k === st.type ? "selected" : ""}>${esc(REPORT_DEFS[k].label)}</option>`).join("")}</select>
            </div>
            ${hasF("category") ? `<div class="field"><label>Category</label><select id="rptCat"><option value="">All Categories</option><option value="Aggregates" ${st.category === "Aggregates" ? "selected" : ""}>Aggregates</option><option value="Fluids" ${st.category === "Fluids" ? "selected" : ""}>Fluids</option><option value="Synthetics" ${st.category === "Synthetics" ? "selected" : ""}>Synthetics</option><option value="Other" ${st.category === "Other" ? "selected" : ""}>Other</option></select></div>` : ""}
            ${hasF("date") ? `<div class="field"><label>From Date</label><input type="date" id="rptFrom" value="${esc(st.from)}" /></div><div class="field"><label>To Date</label><input type="date" id="rptTo" value="${esc(st.to)}" /></div>` : ""}
            ${hasF("status") ? `<div class="field"><label>Status</label><select id="rptStatus"><option value="">All Statuses</option>${(def.statuses || []).map((s) => `<option value="${esc(s)}" ${st.status === s ? "selected" : ""}>${esc(s)}</option>`).join("")}</select></div>` : ""}
            ${hasF("forecast") ? `<div class="field"><label>Forecast Method</label><select id="rptMethod"><option value="auto" ${st.method === "auto" ? "selected" : ""}>Auto</option><option value="moving_average" ${st.method === "moving_average" ? "selected" : ""}>Moving Average</option><option value="weighted_moving_average" ${st.method === "weighted_moving_average" ? "selected" : ""}>Weighted Moving Avg</option><option value="exponential_smoothing" ${st.method === "exponential_smoothing" ? "selected" : ""}>Exponential Smoothing</option><option value="linear_trend" ${st.method === "linear_trend" ? "selected" : ""}>Linear Trend</option></select></div><div class="field"><label>Horizon (Days)</label><input type="number" id="rptHorizon" min="7" max="180" value="${esc(st.horizon)}" /></div>` : ""}
            <div class="field">
              <label>Filter / Search</label>
              <input type="search" id="rptSearch" value="${esc(st.search)}" placeholder="Keyword, code, supplier, customer..." />
            </div>
            <div class="field" style="align-self:end">
              <button type="button" class="btn pri" id="btnRunReport">Generate Report</button>
            </div>
          </div>
        </div>

        <div id="reportOutput"></div>

        ${canTab("analytics") ? `
        <div class="card" style="margin-top:16px">
          <div class="ph" style="margin-bottom:10px">
            <div><h2 style="margin:0">Interactive Drill-Down Explorer</h2><span style="color:var(--muted);font-size:12.5px">Inspect Category, Item ledger, Supplier, or Customer breakdowns.</span></div>
          </div>
          <div class="form">
            <div class="field">
              <label>Dimension</label>
              <select id="drillDim">
                <option value="category" ${st.drillDim === "category" ? "selected" : ""}>Category</option>
                <option value="item" ${st.drillDim === "item" ? "selected" : ""}>Item Ledger</option>
                <option value="supplier" ${st.drillDim === "supplier" ? "selected" : ""}>Supplier</option>
                <option value="customer" ${st.drillDim === "customer" ? "selected" : ""}>Customer</option>
              </select>
            </div>
            <div class="field">
              <label>Filter Key (Optional — e.g., Aggregates or AGG-RDX-001)</label>
              <input id="drillKey" value="${esc(st.drillKey)}" placeholder="Leave blank for summary" />
            </div>
            <div class="field" style="align-self:end">
              <button type="button" class="btn" id="btnRunDrill">Run Drill-Down</button>
            </div>
          </div>
          <div id="drillDownOut"></div>
        </div>` : ""}
      `;

      $("#rptType", main)?.addEventListener("change", (e) => { st.type = e.target.value; st.status = ""; paintShell(); renderReportOutput(); });
      $("#rptCat", main)?.addEventListener("change", (e) => { st.category = e.target.value; renderReportOutput(); });
      $("#rptFrom", main)?.addEventListener("change", (e) => { st.from = e.target.value; renderReportOutput(); });
      $("#rptTo", main)?.addEventListener("change", (e) => { st.to = e.target.value; renderReportOutput(); });
      $("#rptStatus", main)?.addEventListener("change", (e) => { st.status = e.target.value; renderReportOutput(); });
      $("#rptMethod", main)?.addEventListener("change", (e) => { st.method = e.target.value; renderReportOutput(); });
      $("#rptHorizon", main)?.addEventListener("change", (e) => { st.horizon = e.target.value; renderReportOutput(); });
      $("#rptSearch", main)?.addEventListener("input", (e) => { st.search = e.target.value; renderReportOutput(); });
      $("#btnRunReport", main)?.addEventListener("click", renderReportOutput);

      $("#drillDim", main)?.addEventListener("change", (e) => { st.drillDim = e.target.value; renderDrillDownPanel(); });
      $("#btnRunDrill", main)?.addEventListener("click", () => {
        st.drillKey = ($("#drillKey", main)?.value || "").trim();
        renderDrillDownPanel();
      });
    }

    paintShell();
    await renderReportOutput();
    if (canTab("analytics")) renderDrillDownPanel();
  };

  /* ── Router ────────────────────────────────────────────────────── */
  async function navigate() {
    applySidebarVisibility();
    const raw = (location.hash || "#dashboard").replace(/^#/, "");
    const main = $("#main");
    if (!main) return;

    if (!hasAssignedRole()) {
      main.innerHTML = `<div class="banner warn"><div><strong>Account Pending Role Assignment</strong><p style="margin:6px 0 0">Your account is signed in as <code>${esc(BOOT.currentUser)}</code> but does not yet have one of the 4 RVTI roles assigned. Ask the Head of Purchasing to assign your role.</p></div></div>`;
      return;
    }

    const route = views[raw] ? raw : "dashboard";
    if (!canTab(route)) {
      main.innerHTML = `<div class="banner bad"><div><strong>Access Restricted</strong><p style="margin:6px 0 0">Your role (<b>${esc(BOOT.primaryRole)}</b>) does not have access to the <code>${esc(route)}</code> tab.</p></div></div>`;
      return;
    }

    $$(".sb nav a[data-route]").forEach((a) => {
      if (a.dataset.route === route) a.setAttribute("aria-current", "page");
      else a.removeAttribute("aria-current");
    });

    main.innerHTML = `<div class="card" style="text-align:center;padding:48px 20px;color:var(--muted);">Loading ${esc(route)}...</div>`;
    document.body.classList.remove("nav-open");

    try {
      await views[route](main);
    } catch (err) {
      main.innerHTML = `<div class="banner bad">⚠️ <div><strong>Could not load ${esc(route)}:</strong> ${esc(err.message)}</div></div>`;
    }
  }

  $("#globalSearch")?.addEventListener("input", () => {
    const main = $("#main");
    if (main && typeof main._onSearch === "function") {
      main._onSearch();
    } else {
      const q = ($("#globalSearch")?.value || "").toLowerCase();
      $$("tbody tr", main).forEach((r) => {
        r.style.display = r.textContent.toLowerCase().includes(q) ? "" : "none";
      });
      $$("#recentActivityList li", main).forEach((li) => {
        li.style.display = li.textContent.toLowerCase().includes(q) ? "" : "none";
      });
    }
  });

  window.addEventListener("hashchange", navigate);
  applySidebarVisibility();
  if (canTab("ai-assistant")) refreshAlertDot();
  navigate();
})();

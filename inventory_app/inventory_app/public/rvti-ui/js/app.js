/* RVTI Inventory Management System — Danikko Wireframe UI + Live Frappe Integration */
(function () {
  "use strict";

  const BOOT = window.RVTI_BOOT || {
    currentUser: "Administrator",
    userFullname: "Administrator",
    userInitials: "AD",
    userRoles: ["RVTI Admin"],
    primaryRole: "ADMIN",
    isAdmin: 1,
    csrfToken: "",
  };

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

  function money(val) {
    const num = Number(val) || 0;
    return "₱" + num.toLocaleString("en-PH", { minimumFractionDigits: 2, maximumFractionDigits: 2 });
  }

  function fmtNum(val) {
    const num = Number(val) || 0;
    return num.toLocaleString("en-PH", { maximumFractionDigits: 2 });
  }

  function todayStr() {
    return new Date().toISOString().slice(0, 10);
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

  async function api(method, path, body) {
    const headers = { Accept: "application/json" };
    const csrf = getCsrf();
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
      throw new Error(parseFrappeError(json, `Request failed (${res.status})`));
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

  function openModal(title, html, onMount) {
    const backdrop = $("#rvtiModalBackdrop");
    $("#rvtiModalTitle").textContent = title;
    $("#rvtiModalBody").innerHTML = html;
    backdrop.hidden = false;
    if (typeof onMount === "function") onMount($("#rvtiModalBody"));
  }

  function closeModal() {
    $("#rvtiModalBackdrop").hidden = true;
    $("#rvtiModalBody").innerHTML = "";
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

  /* ── Logout & Idle Timeout (30 mins matching auth.py) ─────────── */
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
    idleTimer = setTimeout(() => doLogout(true), 30 * 60 * 1000);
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

  /* ── VIEWS ─────────────────────────────────────────────────────── */
  const views = {};

  /* 1. DASHBOARD */
  views.dashboard = async function (main) {
    const [invRes, suppliers, customers, invoices, pos, grns, stockEntries, recs] = await Promise.all([
      callMethod("inventory_app.inventory_service.get_inventory_items"),
      listResource("RVTI Supplier", ["name", "supplier_name"]),
      listResource("RVTI Customer", ["name", "customer_name"]),
      listResource("RVTI Sales Invoice", ["name", "customer", "posting_date", "status", "total_amount"]),
      listResource("RVTI Purchase Order", ["name", "supplier", "order_date", "status", "total_amount"]),
      listResource("RVTI Goods Received Note", ["name", "purchase_order", "received_date", "status"]),
      listResource("RVTI Stock Entry", ["name", "entry_type", "posting_date", "total_qty", "status"]),
      listResource("RVTI AI Recommendation", ["name", "project_type", "status", "modified"]),
    ]);

    const items = invRes.items || [];
    const totalUnits = items.reduce((s, i) => s + (Number(i.current_stock) || 0), 0);
    const totalCarrying = items.reduce((s, i) => s + (Number(i.carrying_amount) || Number(i.total_inventory_value) || 0), 0);
    const totalSales = invoices.filter((i) => i.status === "Issued").reduce((s, i) => s + (Number(i.total_amount) || 0), 0);

    const donut = buildDonutSvg(items);

    const activity = [
      ...pos.map((p) => ({ av: "PO", title: `${p.name} (${p.status})`, sub: p.supplier, date: p.order_date || "" })),
      ...grns.map((g) => ({ av: "GR", title: `${g.name} (${g.status})`, sub: `For ${g.purchase_order}`, date: g.received_date || "" })),
      ...invoices.map((i) => ({ av: "SI", title: `${i.name} — ${money(i.total_amount)}`, sub: i.customer, date: i.posting_date || "" })),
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
            <button type="button" class="btn pri" id="btnAddItem">+ Add Product</button>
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
                            <button type="button" class="btn sm" data-edit-item="${esc(it.item_code)}">Edit</button>
                            <button type="button" class="btn sm" data-adj-item="${esc(it.item_code)}">Adjust</button>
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
      listResource("RVTI Goods Received Note", ["name", "purchase_order", "supplier", "received_date", "status", "has_discrepancy"]),
      callMethod("inventory_app.inventory_service.get_inventory_items"),
      listResource("RVTI Warehouse", ["name", "warehouse_name"]),
    ]);
    const items = invRes.items || [];
    let selectedSup = suppliers[0]?.name || "";
    let activeTab = "directory";

    function render() {
      const supObj = suppliers.find((s) => s.name === selectedSup) || suppliers[0];
      const supPOs = supObj ? pos.filter((p) => p.supplier === supObj.name) : [];

      main.innerHTML = `
        <div class="ph">
          <div>
            <h1>Suppliers &amp; Procurement</h1>
            <p>Manage RVTI vendors, create Purchase Orders with AI duplicate checks, and acknowledge GRNs.</p>
          </div>
          <div class="row">
            <button type="button" class="btn" id="btnNewSup">+ Add Supplier</button>
            <button type="button" class="btn pri" id="btnNewPO">+ New Purchase Order</button>
            <button type="button" class="btn" id="btnNewGRN">+ Acknowledge GRN</button>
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
                            ${p.status === "Draft" ? `<button type="button" class="btn sm pri" data-po-step="${esc(p.name)}" data-next="Pending Approval">Submit</button>` : ""}
                            ${p.status === "Pending Approval" ? `<button type="button" class="btn sm good" data-po-step="${esc(p.name)}" data-next="Issued">Issue PO</button>` : ""}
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
              <thead><tr><th data-sort>GRN #</th><th data-sort>Purchase Order</th><th data-sort>Supplier</th><th data-sort>Received Date</th><th data-sort>Status</th><th>Discrepancy</th></tr></thead>
              <tbody>
                ${grns.length
                  ? grns
                      .map(
                        (g) => `<tr>
                          <td class="mono t">${esc(g.name)}</td>
                          <td class="mono">${esc(g.purchase_order)}</td>
                          <td>${esc(g.supplier)}</td>
                          <td>${esc(g.received_date)}</td>
                          <td>${statusPill(g.status)}</td>
                          <td>${g.has_discrepancy ? `<span class="pill p-warn">Flagged</span>` : `<span class="pill p-good">Clean</span>`}</td>
                        </tr>`
                      )
                      .join("")
                  : `<tr><td colspan="6" style="text-align:center;color:var(--muted)">No GRNs recorded yet.</td></tr>`}
              </tbody>
            </table>
          </div>`;
      }

      $$("[data-tab]", main).forEach((t) =>
        t.addEventListener("click", () => {
          activeTab = t.dataset.tab;
          render();
        })
      );
      $("#btnNewSup", main)?.addEventListener("click", openSupplierModal);
      $("#btnNewPO", main)?.addEventListener("click", openPOModal);
      $("#btnNewGRN", main)?.addEventListener("click", openGRNModal);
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

    function openPOModal() {
      const lines = [{ item: items[0]?.item_code || "", qty: 10, rate: items[0]?.standard_cost || items[0]?.unit_price || 0 }];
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
        "Acknowledge Goods Received Note (GRN)",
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
          <div class="field full" id="grnLinesWrap"><p style="color:var(--muted)">Loading PO items...</p></div>
          <div class="modal-foot full" style="grid-column:1/-1">
            <button type="button" class="btn" id="mCancel">Cancel</button>
            <button type="submit" class="btn good">Acknowledge &amp; Update Stock</button>
          </div>
        </form>`,
        (body) => {
          async function loadPOItems(poName) {
            try {
              grnLines = await callMethod(
                "inventory_app.rvti_inventory_app.doctype.rvti_goods_received_note.rvti_goods_received_note.get_po_items",
                { purchase_order: poName }
              );
              $("#grnLinesWrap", body).innerHTML = grnLines.length
                ? `<div class="tw"><table><thead><tr><th>Item</th><th class="num">Expected</th><th class="num">Received</th><th class="num">Rejected</th></tr></thead>
                    <tbody>${grnLines
                      .map(
                        (r, i) => `<tr><td>${esc(r.item_name || r.item)}</td><td class="num">${r.ordered_qty - r.previously_received}</td>
                          <td class="num"><input type="number" min="0" step="1" class="qty-input" data-gr="${i}" value="${r.received_qty}"></td>
                          <td class="num"><input type="number" min="0" step="1" class="qty-input" data-gj="${i}" value="0"></td></tr>`
                      )
                      .join("")}</tbody></table></div>`
                : `<p style="color:var(--muted)">All items on this PO are already received.</p>`;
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
            grnLines.forEach((r, i) => {
              r.received_qty = Number($(`[data-gr="${i}"]`, body)?.value || 0);
              r.rejected_qty = Number($(`[data-gj="${i}"]`, body)?.value || 0);
              r.condition = r.rejected_qty > 0 ? "Damaged" : "Good";
            });
            try {
              const doc = await createResource("RVTI Goods Received Note", {
                naming_series: "RVTI-GRN-.YYYY.-.####",
                purchase_order: fd.get("purchase_order"),
                warehouse: fd.get("warehouse"),
                received_date: todayStr(),
                status: "Draft",
                items: grnLines,
              });
              await updateResource("RVTI Goods Received Note", doc.name, { status: "Pending Sign-off" });
              await updateResource("RVTI Goods Received Note", doc.name, {
                status: "Acknowledged",
                resolution: doc.has_discrepancy ? "Confirm Accepted Quantities" : "",
                discrepancy_note: doc.has_discrepancy ? "Verified on delivery intake." : "",
              });
              toast(`GRN ${doc.name} acknowledged and inventory updated!`);
              closeModal();
              activeTab = "grns";
              views.suppliers(main);
            } catch (err) {
              toast(err.message, "bad");
            }
          });
        }
      );
    }

    render();
  };

  /* 4. CUSTOMERS & SALES INVOICES */
  views.customers = async function (main) {
    const [customers, invoices, invRes] = await Promise.all([
      listResource("RVTI Customer", ["name", "customer_name", "contact_person", "email", "phone", "billing_address", "shipping_address", "notes"], "customer_name asc"),
      listResource("RVTI Sales Invoice", ["name", "customer", "posting_date", "status", "total_amount", "stock_deducted"]),
      callMethod("inventory_app.inventory_service.get_inventory_items"),
    ]);
    const items = invRes.items || [];
    let activeTab = "invoices";

    function render() {
      const q = ($("#globalSearch")?.value || "").toLowerCase().trim();
      main.innerHTML = `
        <div class="ph">
          <div>
            <h1>Customers &amp; Sales</h1>
            <p>Manage RVTI customer profiles and issue stock-checked Sales Invoices.</p>
          </div>
          <div class="row">
            <button type="button" class="btn" id="btnNewCust">+ Add Customer</button>
            <button type="button" class="btn pri" id="btnNewInv">+ New Sales Invoice</button>
          </div>
        </div>

        <div class="card">
          <div class="tabs" role="tablist">
            <button type="button" role="tab" data-ctab="invoices" aria-selected="${activeTab === "invoices"}">Sales Invoices (${invoices.length})</button>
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
              <thead><tr><th data-sort>Invoice #</th><th data-sort>Customer</th><th data-sort>Date</th><th data-sort>Status</th><th data-sort class="num">Total</th><th>Actions</th></tr></thead>
              <tbody>
                ${list.length
                  ? list
                      .map(
                        (inv) => `<tr>
                          <td class="mono t">${esc(inv.name)}</td>
                          <td>${esc(inv.customer)}</td>
                          <td>${esc(inv.posting_date)}</td>
                          <td>${statusPill(inv.status)}</td>
                          <td class="num" data-v="${inv.total_amount || 0}">${money(inv.total_amount)}</td>
                          <td>
                            ${inv.status === "Draft" ? `<button type="button" class="btn sm pri" data-issue-inv="${esc(inv.name)}">Issue Invoice</button>` : ""}
                            ${inv.status === "Issued" ? `<button type="button" class="btn sm" data-cancel-inv="${esc(inv.name)}">Cancel</button>` : ""}
                          </td>
                        </tr>`
                      )
                      .join("")
                  : `<tr><td colspan="6" style="text-align:center;color:var(--muted)">No sales invoices recorded yet.</td></tr>`}
              </tbody>
            </table>
          </div>`;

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
        $$("[data-cancel-inv]", body).forEach((b) =>
          b.addEventListener("click", async () => {
            try {
              await updateResource("RVTI Sales Invoice", b.dataset.cancelInv, { status: "Cancelled" });
              toast(`Invoice ${b.dataset.cancelInv} cancelled & stock restored.`);
              views.customers(main);
            } catch (err) {
              toast(err.message, "bad");
            }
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
      const lines = [{ item: items[0]?.item_code || "", qty: 1, rate: items[0]?.unit_price || 0 }];
      openModal(
        "Generate Sales Invoice",
        `<form id="invForm" class="form">
          <div class="field full"><label>Customer *</label>
            <select name="customer" required>
              ${customers.map((c) => `<option value="${esc(c.name)}">${esc(c.customer_name)}</option>`).join("")}
            </select>
          </div>
          <div class="field full">
            <label>Invoice Items (Checked Against Live Stock)</label>
            <div id="invLinesBox"></div>
            <button type="button" class="btn sm" id="btnAddInvLine" style="margin-top:8px;align-self:flex-start">+ Add Item</button>
          </div>
          <div class="modal-foot full" style="grid-column:1/-1">
            <button type="button" class="btn" id="mCancel">Cancel</button>
            <button type="submit" class="btn pri">Save &amp; Issue Invoice</button>
          </div>
        </form>`,
        (body) => {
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
                  <input type="number" min="1" step="1" data-iq="${i}" value="${l.qty}" class="qty-input">
                  <input type="number" min="0" step="0.01" data-ir="${i}" value="${l.rate}" class="qty-input">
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
              inp.addEventListener("input", () => { lines[Number(inp.dataset.ir)].rate = Number(inp.value) || 0; })
            );
            $$("[data-irm]", body).forEach((b) =>
              b.addEventListener("click", () => { lines.splice(Number(b.dataset.irm), 1); paintLines(); })
            );
          }
          paintLines();
          $("#btnAddInvLine", body).addEventListener("click", () => {
            lines.push({ item: items[0]?.item_code || "", qty: 1, rate: items[0]?.unit_price || 0 });
            paintLines();
          });
          $("#mCancel", body).addEventListener("click", closeModal);
          $("#invForm", body).addEventListener("submit", async (e) => {
            e.preventDefault();
            const fd = new FormData(e.target);
            try {
              const doc = await createResource("RVTI Sales Invoice", {
                naming_series: "RVTI-SI-.YYYY.-.####",
                customer: fd.get("customer"),
                posting_date: todayStr(),
                status: "Draft",
                items: lines.map((l) => ({ item: l.item, qty: l.qty, rate: l.rate })),
              });
              await updateResource("RVTI Sales Invoice", doc.name, { status: "Issued" });
              toast(`Invoice ${doc.name} issued & inventory deducted.`);
              closeModal();
              activeTab = "invoices";
              views.customers(main);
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

  /* 5. BOOKS (PAS 2 VALUATION + STOCK LEDGER) */
  views.books = async function (main) {
    const [invRes, stockEntries] = await Promise.all([
      callMethod("inventory_app.inventory_service.get_inventory_items"),
      listResource("RVTI Stock Entry", ["name", "entry_type", "posting_date", "supplier", "customer", "reference_doc", "total_qty", "total_value", "status"]),
    ]);
    const items = invRes.items || [];
    const totalCostVal = items.reduce((s, i) => s + (Number(i.total_inventory_value) || 0), 0);
    const totalCarrying = items.reduce((s, i) => s + (Number(i.carrying_amount) || 0), 0);
    const totalWriteDown = items.reduce((s, i) => s + (Number(i.write_down_amount) || 0), 0);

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
    const [pos, grns, invs, stockEntries, recs] = await Promise.all([
      listResource("RVTI Purchase Order", ["name", "supplier", "order_date", "status", "total_amount"]),
      listResource("RVTI Goods Received Note", ["name", "purchase_order", "received_date", "status"]),
      listResource("RVTI Sales Invoice", ["name", "customer", "posting_date", "status", "total_amount"]),
      listResource("RVTI Stock Entry", ["name", "entry_type", "posting_date", "status", "total_value"]),
      listResource("RVTI AI Recommendation", ["name", "project_type", "status", "total_estimated_cost", "modified"]),
    ]);

    const docs = [
      ...pos.map((d) => ({ id: d.name, type: "Purchase Order", party: d.supplier, date: d.order_date, status: d.status, val: d.total_amount })),
      ...grns.map((d) => ({ id: d.name, type: "Goods Received Note", party: d.purchase_order, date: d.received_date, status: d.status, val: null })),
      ...invs.map((d) => ({ id: d.name, type: "Sales Invoice", party: d.customer, date: d.posting_date, status: d.status, val: d.total_amount })),
      ...stockEntries.map((d) => ({ id: d.name, type: `Stock Entry (${d.entry_type})`, party: "-", date: d.posting_date, status: d.status, val: d.total_value })),
      ...recs.map((d) => ({ id: d.name, type: "AI Material Plan", party: d.project_type, date: String(d.modified || "").slice(0, 10), status: d.status, val: d.total_estimated_cost })),
    ].sort((a, b) => String(b.date || "").localeCompare(String(a.date || "")));

    function render() {
      const q = ($("#globalSearch")?.value || "").toLowerCase().trim();
      const filtered = docs.filter((d) => !q || `${d.id} ${d.type} ${d.party} ${d.status}`.toLowerCase().includes(q));
      main.innerHTML = `
        <div class="ph">
          <div>
            <h1>Documents &amp; Audit Records</h1>
            <p>Unified register across Purchase Orders, GRNs, Sales Invoices, Stock Entries, and AI Plans.</p>
          </div>
        </div>
        <div class="card">
          <div class="tw">
            <table>
              <thead><tr><th data-sort>Document ID</th><th data-sort>Type</th><th data-sort>Reference / Party</th><th data-sort>Date</th><th data-sort>Status</th><th data-sort class="num">Value</th></tr></thead>
              <tbody>
                ${filtered.length
                  ? filtered
                      .map(
                        (d) => `<tr>
                          <td class="mono t">${esc(d.id)}</td>
                          <td>${esc(d.type)}</td>
                          <td>${esc(d.party)}</td>
                          <td>${esc(d.date || "-")}</td>
                          <td>${statusPill(d.status)}</td>
                          <td class="num">${d.val != null ? money(d.val) : "-"}</td>
                        </tr>`
                      )
                      .join("")
                  : `<tr><td colspan="6" style="text-align:center;color:var(--muted)">No documents recorded yet.</td></tr>`}
              </tbody>
            </table>
          </div>
        </div>
      `;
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
            <h1>AI Project Material Recommender</h1>
            <p>Human-in-the-Loop (HITL) estimation: generate material lists, review stock &amp; duplicate PO flags, edit quantities, and approve.</p>
          </div>
          <div class="row">
            <span class="pill p-info">HITL Guarded</span>
            ${alertTotal > 0 ? `<span class="pill p-warn">${alertTotal} Low-Stock Alert(s)</span>` : `<span class="pill p-good">Stock Healthy</span>`}
          </div>
        </div>

        <!-- Prompt / Create Project Recommendation -->
        <div class="card">
          <h2>✨ Ask AI to Suggest Materials for a Project</h2>
          <form id="aiPromptForm" class="form">
            <div class="field full">
              <label>Project Prompt / Scope Description</label>
              <input name="project_description" placeholder="e.g., 50 sq.m roof deck waterproofing in Makati, or 15 cu.m foundation footing" />
            </div>
            <div class="field">
              <label>Project Type *</label>
              <select name="project_type" id="aiProjType" required>
                ${(projectTypes || []).map((p) => `<option value="${esc(p.type)}">${esc(p.type)} — ${esc(p.description)}</option>`).join("")}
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
              <input type="number" step="0.1" min="0" name="area_sqm" value="50" />
            </div>
            <div class="field">
              <label>Volume (cu. meters) / Length (m)</label>
              <div style="display:flex;gap:8px">
                <input type="number" step="0.1" min="0" name="volume_cum" placeholder="Volume (m³)" value="0" />
                <input type="number" step="0.1" min="0" name="length_m" placeholder="Length (m)" value="0" />
              </div>
            </div>
            <div class="field full" style="align-items:flex-start">
              <button type="submit" class="btn pri" id="btnGenAI">✨ Generate AI Material Suggestions</button>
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
          toast(`AI suggested ${res.total_items} materials (${res.generation_time_ms}ms)!`);
          views["ai-assistant"](main);
        } catch (err) {
          toast(err.message, "bad");
          btn.disabled = false;
          btn.textContent = "✨ Generate AI Material Suggestions";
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
      const editable = doc.status === "Pending Review" || doc.status === "Draft";
      const lines = doc.items || [];
      return `
        <div class="ph" style="margin-bottom:14px">
          <div>
            <h2 style="margin:0;font-size:19px">${esc(doc.name)} — ${esc(doc.project_type)}</h2>
            <p style="margin:4px 0 0;color:var(--muted)">${esc(doc.project_description || "No description provided")} • Confidence: <b>${doc.ai_confidence || 0}%</b></p>
          </div>
          ${statusPill(doc.status)}
        </div>

        ${doc.duplicate_po_warning ? `<div class="banner warn">⚠️ <div><strong>Duplicate PO Warning:</strong><pre style="margin:6px 0 0;white-space:pre-wrap;font-family:inherit">${esc(doc.duplicate_po_details)}</pre></div></div>` : ""}
        ${doc.low_stock_alerts ? `<div class="banner bad">🔴 <div><strong>Low Stock Warnings:</strong><pre style="margin:6px 0 0;white-space:pre-wrap;font-family:inherit">${esc(doc.low_stock_alerts)}</pre></div></div>` : ""}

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
                      (row, idx) => `<tr>
                        <td class="t">${esc(row.item_name || row.item)}<br><small style="color:var(--muted);font-weight:400">${esc(row.item)} • ${esc(row.source || "AI Suggested")}</small></td>
                        <td class="num">${fmtNum(row.suggested_qty)} ${esc(row.unit)}</td>
                        <td class="num">
                          ${editable
                            ? `<input type="number" step="0.1" min="0" class="qty-input" data-edit-qty="${idx + 1}" value="${row.approved_qty ?? row.suggested_qty}">`
                            : `<b>${fmtNum(row.approved_qty ?? row.suggested_qty)}</b>`}
                        </td>
                        <td class="num">${fmtNum(row.current_stock)} ${esc(row.unit)}</td>
                        <td>${statusPill(row.stock_status)}${row.shortage_qty > 0 ? `<br><small style="color:var(--bad)">Short: ${fmtNum(row.shortage_qty)}</small>` : ""}</td>
                        <td class="num">${money(row.estimated_cost || 0)}</td>
                      </tr>`
                    )
                    .join("")
                : `<tr><td colspan="6" style="text-align:center;color:var(--muted)">No matching catalog items found for this project type.</td></tr>`}
            </tbody>
          </table>
        </div>

        ${doc.status === "Pending Review" && lines.length
          ? `<div class="row" style="justify-content:flex-end">
              <button type="button" class="btn danger" id="btnRejectRec">❌ Reject</button>
              <button type="button" class="btn good" id="btnApproveRec">✅ Approve &amp; Allocate Stock</button>
            </div>`
          : doc.reviewed_by
          ? `<div class="banner good">✅ Reviewed by <b>${esc(doc.reviewed_by)}</b> — ${esc(doc.review_remarks || doc.status)}</div>`
          : ""}
      `;
    }

    function bindReviewHandlers(root) {
      if (!activeDoc) return;
      $$("[data-edit-qty]", root).forEach((inp) => {
        inp.addEventListener("change", async () => {
          try {
            await callMethod("inventory_app.ai.hitl_controller.update_recommendation_item", {
              recommendation_id: activeDoc.name,
              item_idx: Number(inp.dataset.editQty),
              approved_qty: Number(inp.value) || 0,
            });
            toast("Quantity updated (marked User Edited).");
            await selectRec(activeDoc.name);
          } catch (err) {
            toast(err.message, "bad");
          }
        });
      });

      $("#btnApproveRec", root)?.addEventListener("click", async () => {
        if (!confirm(`Approve ${activeDoc.name}? Available stock will be allocated into a draft Stock Entry, and shortages flagged for Purchase Order.`)) return;
        try {
          const res = await callMethod("inventory_app.ai.hitl_controller.approve_recommendation", {
            recommendation_id: activeDoc.name,
            reviewer_remarks: "Approved via RVTI Portal",
          });
          toast(res.message || "Recommendation approved!");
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

  /* 8. SETTINGS */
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
            <div><dt>Session Timeout</dt><dd>30 minutes idle expiry</dd></div>
          </dl>
          <div class="row" style="margin-top:18px">
            <a href="/rvti-roles" class="btn pri">Manage Users &amp; Roles</a>
            <a href="/app/rvti-inventory" class="btn">Open Frappe Desk (Admin)</a>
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

  /* ── Router ────────────────────────────────────────────────────── */
  async function navigate() {
    const raw = (location.hash || "#dashboard").replace(/^#/, "");
    const route = views[raw] ? raw : "dashboard";
    const main = $("#main");
    if (!main) return;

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
  refreshAlertDot();
  navigate();
})();

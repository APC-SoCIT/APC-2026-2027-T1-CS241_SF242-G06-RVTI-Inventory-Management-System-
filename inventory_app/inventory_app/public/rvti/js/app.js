/* App shell: login/register (UC-01), role-based navigation, routing, session timeout. */
(function (R) {
  const { esc, $, $$ } = R, C = R.config;
  const NAV = [
    { id: 'dashboard', label: 'Overview', perm: 'dashboard' },
    { id: 'inventory', label: 'Inventory', perm: 'inventory' },
    { id: 'grn', label: 'Goods received', perm: 'grn' },
    { id: 'purchase-orders', label: 'Purchase orders', perm: 'po' },
    { id: 'invoices', label: 'Sales invoices', perm: 'invoice' },
    { id: 'delivery-receipts', label: 'Delivery receipts', perm: 'dr' },
    { id: 'incidents', label: 'Incident reports', perm: 'incident' },
    { id: 'reports', label: 'Reports', perm: 'reports' }
  ];
  const app = () => $('#app');
  let idleTimer = null, user = null;

  /* ---------- Session timeout ---------- */
  function armIdle() {
    clearTimeout(idleTimer);
    idleTimer = setTimeout(() => logout('timeout'), C.sessionMinutes * 60 * 1000);
  }
  ['click', 'keydown', 'mousemove', 'touchstart'].forEach(ev => document.addEventListener(ev, () => { if (user) armIdle(); }, { passive: true }));

  async function logout(reason) {
    clearTimeout(idleTimer);
    await R.api.auth.logout();
    user = null; R.cache = {};
    try { sessionStorage.clear(); } catch (e) { /* ignore */ }
    if (reason === 'timeout') sessionStorage.setItem('rvti.notice', `You were signed out after ${C.sessionMinutes} minutes of inactivity. Sign in to continue.`);
    location.hash = '';
    renderAuth();
  }

  /* ---------- Login / Register ---------- */
  function renderAuth(tab = 'login', prefill = {}) {
    const notice = sessionStorage.getItem('rvti.notice'); sessionStorage.removeItem('rvti.notice');
    const demos = R.mockApi && C.showDemoAccounts && C.backend === 'mock'
      ? `<div class="demo"><strong>Demo accounts</strong> (password: demo1234)<div class="demo-list">${[['purchasing', 'Purchasing'], ['sales', 'Sales'], ['accounting', 'Accounting'], ['warehouse', 'Warehouse']].map(([k, l]) => `<button class="btn sm" data-demo="${k}@rvti.test">${l}</button>`).join('')}</div></div>` : '';
    app().innerHTML = `<div class="auth">
      <div class="auth-hero"><div><h1>Know what is on the shelf.</h1><p>Stock, deliveries, orders and invoices for RVTI, in one place and in step with what the warehouse actually holds.</p></div>
        <div class="shelf" aria-hidden="true">${[60, 84, 46, 90, 70, 38, 78, 56, 88, 64].map(h => `<span style="height:${h}%"></span>`).join('')}</div></div>
      <div class="auth-form">
        <div class="tabs" role="tablist"><button role="tab" id="t-login" aria-selected="${tab === 'login'}">Sign in</button><button role="tab" id="t-reg" aria-selected="${tab === 'register'}">Register</button></div>
        ${notice ? `<div class="note warn">${esc(notice)}</div>` : ''}
        ${prefill.ok ? `<div class="note">${esc(prefill.ok)}</div>` : ''}
        <div id="auth-err" class="note warn hidden" role="alert"></div>
        ${tab === 'login' ? `
          <div class="field"><label for="a-email">Email</label><input id="a-email" type="email" autocomplete="username" value="${esc(prefill.email || '')}"></div>
          <div class="field"><label for="a-pass">Password</label><input id="a-pass" type="password" autocomplete="current-password"></div>
          <button class="btn primary" id="go">Sign in</button>` : `
          <div class="field"><label for="a-name">Full name</label><input id="a-name" type="text" autocomplete="name"></div>
          <div class="field"><label for="a-email">Work email</label><input id="a-email" type="email" autocomplete="username"></div>
          <div class="field"><label for="a-role">Role</label><select id="a-role">${R.opts(Object.entries(R.ROLES).map(([v, l]) => ({ value: v, label: l })), '', 'Choose your role')}</select></div>
          <div class="grid2"><div class="field"><label for="a-pass">Password</label><input id="a-pass" type="password" autocomplete="new-password"><span class="hint">At least 8 characters.</span></div>
          <div class="field"><label for="a-pass2">Confirm password</label><input id="a-pass2" type="password" autocomplete="new-password"></div></div>
          <button class="btn primary" id="go">Create account</button>`}
        ${tab === 'login' ? demos : ''}
      </div></div>`;
    $('#t-login').addEventListener('click', () => renderAuth('login'));
    $('#t-reg').addEventListener('click', () => renderAuth('register'));
    const err = m => { const b = $('#auth-err'); b.textContent = m; b.classList.remove('hidden'); };
    const submit = async () => {
      const v = id => ($('#' + id) ? $('#' + id).value : '');
      try {
        if (tab === 'login') {
          if (!v('a-email').trim() || !v('a-pass')) return err('Enter your email and password.');
          user = await R.api.auth.login(v('a-email'), v('a-pass'));
          enter();
        } else {
          const missing = [['a-name', 'full name'], ['a-email', 'work email'], ['a-role', 'role'], ['a-pass', 'password'], ['a-pass2', 'password confirmation']].filter(([id]) => !v(id).trim()).map(x => x[1]);
          if (missing.length) return err(`Complete the missing fields: ${missing.join(', ')}.`);
          if (v('a-pass').length < 8) return err('Use a password of at least 8 characters.');
          if (v('a-pass') !== v('a-pass2')) return err('The two passwords don\'t match.');
          await R.api.auth.register({ name: v('a-name'), email: v('a-email'), role: v('a-role'), password: v('a-pass') });
          renderAuth('login', { email: v('a-email').trim().toLowerCase(), ok: 'Account created. Sign in to open your dashboard.' });
        }
      } catch (e) { err(e.message); }
    };
    $('#go').addEventListener('click', submit);
    $$('.auth-form input').forEach(i => i.addEventListener('keydown', e => { if (e.key === 'Enter') submit(); }));
    $$('[data-demo]').forEach(b => b.addEventListener('click', () => { $('#a-email').value = b.dataset.demo; $('#a-pass').value = 'demo1234'; submit(); }));
  }

  /* ---------- Shell & routing ---------- */
  function parseHash() {
    const raw = location.hash.replace(/^#\/?/, ''), [route, qs] = raw.split('?');
    const query = {}; new URLSearchParams(qs || '').forEach((v, k) => { query[k] = v; });
    return { route: route || 'dashboard', query };
  }
  const navigate = h => { if (location.hash === h) route(); else location.hash = h; };

  function enter() {
    armIdle();
    const isEmbedded = (window.self !== window.top);
    document.body.classList.toggle('is-embedded', isEmbedded);

    app().innerHTML = `<div class="shell ${isEmbedded ? 'embedded' : ''}">
      <aside class="rail">
        <div class="rail-header">
          <div class="brand">
            <span class="brand-rvti">RVTI</span> <span class="brand-system">System</span>
            <small>Warehouse &amp; purchasing</small>
          </div>
          <button type="button" class="rail-toggle-btn" id="railToggleBtn" title="Toggle Rail Navigation">☰</button>
        </div>
        <nav class="nav" id="nav" aria-label="Main"></nav>
        <div class="who">
          <div><strong>${esc(user.name)}</strong><span>${esc(R.ROLES[user.role] || user.role)}</span></div>
          <button class="btn sm" id="out">Sign out</button>
        </div>
      </aside>
      <main id="view" tabindex="-1"></main>
    </div>`;

    $('#nav').innerHTML = NAV.filter(n => R.can(user, n.perm)).map(n => `<a href="#/${n.id}" data-nav="${n.id}">${esc(n.label)}</a>`).join('');
    $('#out')?.addEventListener('click', () => {
      if (confirm('Are you sure you want to log out?')) logout();
    });
    $('#railToggleBtn')?.addEventListener('click', () => {
      document.querySelector('.shell')?.classList.toggle('rail-collapsed');
    });
    route();
  }

  async function route() {
    if (!user) return;
    let { route: id, query } = parseHash();
    const entry = NAV.find(n => n.id === id);
    if (!entry || !R.can(user, entry.perm)) { id = 'dashboard'; query = {}; if (location.hash !== '#/dashboard') history.replaceState(null, '', '#/dashboard'); }
    $$('[data-nav]').forEach(a => a.classList.toggle('active', a.dataset.nav === id));
    const root = $('#view'); root._handled = false;
    root.innerHTML = '<p class="muted">Loading...</p>';
    try { await R.views[id](root, { user, query, navigate }); root.focus({ preventScroll: true }); }
    catch (e) { root.innerHTML = `<div class="note warn"><strong>This page couldn't load.</strong> ${esc(e.message)}</div>`; }
  }
  window.addEventListener('hashchange', route);

  /* ---------- Boot ---------- */
  (async function boot() {
    if (C.backend === 'frappe' && R.frappeApi) R.api = R.frappeApi;
    try { user = await R.api.auth.current(); } catch (e) { user = null; }

    // Auto-authenticate when loaded inside iframe so sidebar navigation works instantly
    if (!user && (window.self !== window.top)) {
      try {
        user = await R.api.auth.login('purchasing@rvti.test', 'demo1234');
      } catch (e) {
        user = null;
      }
    }

    if (user) enter(); else renderAuth();
  })();
})(window.RVTI);

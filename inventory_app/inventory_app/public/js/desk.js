// RVTI Quick Navigation Buttons for Frappe Desk
frappe.provide('rvti');

function injectRvtiNavbar() {
    if ($('#rvti-desk-nav').length) return;

    // Find the right-side navbar items (near notifications bell and user avatar)
    const target = $('.navbar-nav:has(.dropdown-notifications), .navbar .nav.navbar-nav:last, header .navbar-nav:last');
    if (!target.length) {
        setTimeout(injectRvtiNavbar, 400);
        return;
    }

    const navItem = $(`
        <li class="nav-item" id="rvti-desk-nav" style="display:flex;align-items:center;gap:6px;margin-right:8px;">
            <a href="/rvti-roles" class="btn btn-xs" style="background:#f59e0b;color:#070d14;font-weight:700;border-radius:6px;padding:3px 9px;font-size:12px;text-decoration:none;display:inline-flex;align-items:center;gap:4px;box-shadow:0 0 8px rgba(245,158,11,0.3);">
                <span>👑</span> RVTI Roles
            </a>
            <a href="/app/rvti-item" class="btn btn-xs" style="background:rgba(21,128,61,0.2);color:#22c55e;border:1px solid rgba(34,197,94,0.4);font-weight:600;border-radius:6px;padding:3px 8px;font-size:12px;text-decoration:none;display:inline-flex;align-items:center;gap:3px;">
                <span>📦</span> Items
            </a>
        </li>
    `);

    target.prepend(navItem);
}

$(document).on('toolbar_setup', injectRvtiNavbar);
$(document).ready(function() {
    injectRvtiNavbar();
    setTimeout(injectRvtiNavbar, 600);
    setTimeout(injectRvtiNavbar, 1500);
});

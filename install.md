# RVTI Inventory Management System — Installation & Run Guide

## 1. Automated GitHub Codespaces Setup

This repository uses an automated Dev Container (`.devcontainer/devcontainer.json`). Manual script execution is no longer required:

* **On Creation (`postCreateCommand`):** `.devcontainer/setup.sh` automatically provisions MariaDB, Redis, Frappe Bench v15, site `mysite.localhost`, and installs `inventory_app`.
* **On Relaunch / Boot (`postStartCommand`):** `.devcontainer/start.sh` automatically starts MariaDB, Redis, verifies database permissions, and launches Frappe Bench in the background.

---

## 2. Managing the Application

### Check Bench Status & Logs
```bash
# Check if bench is running
pgrep -f "frappe.utils.bench_helper"

# View real-time application logs
tail -f /tmp/frappe-bench.log
```

### Manual Start / Restart
```bash
# Start background services & bench automatically
bash .devcontainer/start.sh

# Or run bench in the foreground (interactive)
cd /workspaces/frappe-bench
bench start
```

---

## 3. Site & Login Credentials

* **Site URL:** `http://localhost:8000` (or your forwarded Codespaces port URL)
* **Frappe Desk Admin:** `Administrator` / `admin`
* **MariaDB Root:** `root` / `root`
* **RVTI Prototype UI:** `/assets/inventory_app/rvti/index.html` (or `/rvti_demo`)
  * **Demo Accounts (Password: `demo1234`):**
    * `purchasing@rvti.test`
    * `sales@rvti.test`
    * `accounting@rvti.test`
    * `warehouse@rvti.test`

---

## 4. Opening and Sharing in Codespaces

1. Open the **Ports** tab in VS Code (bottom panel).
2. Right-click port **8000** (`Frappe Web`).
3. Set **Port Visibility** to **Public** to allow direct browser access without requiring GitHub login.
4. Click the globe icon or copy the forwarded address URL:
   ```text
   https://<codespace-name>-8000.app.github.dev/assets/inventory_app/rvti/index.html
   ```

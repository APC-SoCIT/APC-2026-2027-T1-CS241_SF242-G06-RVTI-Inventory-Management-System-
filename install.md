

https://upgraded-sniffle-7v674gv5q792x5xv-8000.app.github.dev/


#!/bin/bash
set -e



echo "Starting MariaDB & Redis services..."
sudo service mariadb start
sudo service redis-server start
sleep 2

REPO="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
BENCH_DIR="/workspaces/frappe-bench"

# If bench doesn't exist yet, run setup.sh
if [ ! -d "$BENCH_DIR" ]; then
    bash "$REPO/.devcontainer/setup.sh"
    exit 0
fi

# Ensure site database user has permissions in MariaDB
if [ -f "$BENCH_DIR/sites/mysite.localhost/site_config.json" ]; then
    python3 -c "
import json, subprocess
with open('$BENCH_DIR/sites/mysite.localhost/site_config.json') as f:
    cfg = json.load(f)
u, p = cfg['db_name'], cfg['db_password']
sql = f\"GRANT ALL PRIVILEGES ON \`{u}\`.* TO '{u}'@'localhost' IDENTIFIED BY '{p}'; GRANT ALL PRIVILEGES ON \`{u}\`.* TO '{u}'@'127.0.0.1' IDENTIFIED BY '{p}'; FLUSH PRIVILEGES;\"
subprocess.run(['sudo', 'mariadb', '-e', sql], check=True)
" 2>/dev/null || true
fi

# Ensure inventory_app is linked to frappe-bench
mkdir -p "$BENCH_DIR/apps"
if [ -d "$BENCH_DIR/apps/inventory_app" ] && [ ! -L "$BENCH_DIR/apps/inventory_app" ]; then
    rm -rf "$BENCH_DIR/apps/inventory_app"
fi
ln -sfn "$REPO/inventory_app" "$BENCH_DIR/apps/inventory_app"

if [ -f "$BENCH_DIR/sites/apps.txt" ]; then
    if ! grep -qx "inventory_app" "$BENCH_DIR/sites/apps.txt"; then
        echo "inventory_app" >> "$BENCH_DIR/sites/apps.txt"
    fi
fi

"$BENCH_DIR/env/bin/pip" install -e "$REPO/inventory_app" --quiet
cd "$BENCH_DIR"
bench --site mysite.localhost install-app inventory_app 2>/dev/null || true
bench --site mysite.localhost set-config developer_mode 1
bench --site mysite.localhost migrate
bench --site mysite.localhost clear-cache
bench build --app inventory_app 2>/dev/null || true

echo "DONE. Frappe is running or ready to run."
echo "To start bench in foreground: cd /workspaces/frappe-bench && bench start"

# ── Auto-Start Configuration on Codespaces Boot ────────────────────────
cat << 'EOF' | sudo tee /usr/local/bin/rvti-autostart.sh > /dev/null
#!/bin/bash
sudo service mariadb start
sudo service redis-server start

# Automatically ensure site DB user permissions in MariaDB
if [ -f "/workspaces/frappe-bench/sites/mysite.localhost/site_config.json" ]; then
    python3 -c "
import json, subprocess
with open('/workspaces/frappe-bench/sites/mysite.localhost/site_config.json') as f:
    cfg = json.load(f)
u, p = cfg['db_name'], cfg['db_password']
sql = f\"GRANT ALL PRIVILEGES ON \`{u}\`.* TO '{u}'@'localhost' IDENTIFIED BY '{p}'; GRANT ALL PRIVILEGES ON \`{u}\`.* TO '{u}'@'127.0.0.1' IDENTIFIED BY '{p}'; FLUSH PRIVILEGES;\"
subprocess.run(['sudo', 'mariadb', '-e', sql], check=True)
" 2>/dev/null || true
fi

if ! pgrep -f "frappe.utils.bench_helper" > /dev/null; then
    cd /workspaces/frappe-bench
    nohup bench start > /tmp/frappe-bench.log 2>&1 &
fi
EOF
sudo chmod +x /usr/local/bin/rvti-autostart.sh

if ! grep -q "rvti-autostart.sh" ~/.bashrc 2>/dev/null; then
    echo "/usr/local/bin/rvti-autostart.sh" >> ~/.bashrc
fi

/usr/local/bin/rvti-autostart.sh
echo "✅ Auto-start installed! Bench is running in the background."

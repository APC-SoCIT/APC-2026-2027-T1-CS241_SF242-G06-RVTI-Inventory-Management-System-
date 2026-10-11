#!/usr/bin/env bash
set -euo pipefail

BENCH_DIR="/workspaces/frappe-bench"
BENCH_VENV="$HOME/.venvs/frappe-bench-cli"
export PATH="$BENCH_VENV/bin:$PATH"

echo "==> [1/4] Stopping any existing Frappe processes..."
pkill -f 'frappe.utils.bench_helper' 2>/dev/null || true
sleep 2

echo "==> [2/4] Ensuring MariaDB & Redis services are active..."
sudo service mariadb start
sudo service redis-server start

# Configure root privileges
sudo mariadb -e "ALTER USER 'root'@'localhost' IDENTIFIED BY 'root'; FLUSH PRIVILEGES;" 2>/dev/null || true
sudo mariadb -u root -proot -e "CREATE USER IF NOT EXISTS 'root'@'127.0.0.1' IDENTIFIED BY 'root'; GRANT ALL PRIVILEGES ON *.* TO 'root'@'localhost' WITH GRANT OPTION; GRANT ALL PRIVILEGES ON *.* TO 'root'@'127.0.0.1' WITH GRANT OPTION; FLUSH PRIVILEGES;" 2>/dev/null || true

echo "==> [3/4] Rebuilding site mysite.localhost with --force..."
cd "$BENCH_DIR"

# Drop old db if it exists
if [ -f "sites/mysite.localhost/site_config.json" ]; then
  db_name="$(python3 -c "import json; print(json.load(open('sites/mysite.localhost/site_config.json')).get('db_name', ''))" 2>/dev/null || true)"
  if [ -n "$db_name" ]; then
    sudo mariadb -u root -proot -e "DROP DATABASE IF EXISTS \`$db_name\`;" 2>/dev/null || true
  fi
fi
rm -rf sites/mysite.localhost

bench new-site mysite.localhost \
  --force \
  --mariadb-root-password root \
  --admin-password admin \
  --mariadb-user-host-login-scope='%'

bench --site mysite.localhost set-config developer_mode 1
bench --site mysite.localhost install-app inventory_app
bench --site mysite.localhost migrate
bench --site mysite.localhost clear-cache
bench build --app inventory_app || true

echo "==> [4/4] Starting Frappe Bench in background..."
nohup bench start > /tmp/frappe-bench.log 2>&1 </dev/null &
disown

echo "==================================================================="
echo "✅ SUCCESS: mysite.localhost has been rebuilt and started!"
echo "   Site URL: http://localhost:8000"
echo "   Sign In : Administrator / admin"
echo "==================================================================="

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

echo "==> [3/4] Purging old site database & user credentials..."
cd "$BENCH_DIR"

# Identify and drop any old site DB and DB user
if [ -f "sites/mysite.localhost/site_config.json" ]; then
  old_db="$(python3 -c "import json; print(json.load(open('sites/mysite.localhost/site_config.json')).get('db_name', ''))" 2>/dev/null || true)"
  if [ -n "$old_db" ]; then
    sudo mariadb -u root -proot -e "
      DROP DATABASE IF EXISTS \`$old_db\`;
      DROP USER IF EXISTS '$old_db'@'localhost';
      DROP USER IF EXISTS '$old_db'@'127.0.0.1';
      DROP USER IF EXISTS '$old_db'@'%';
      FLUSH PRIVILEGES;
    " 2>/dev/null || true
  fi
fi

# Explicitly drop default hash user as well
sudo mariadb -u root -proot -e "
  DROP DATABASE IF EXISTS \`_c86550f18ffb5bd0\`;
  DROP USER IF EXISTS '_c86550f18ffb5bd0'@'localhost';
  DROP USER IF EXISTS '_c86550f18ffb5bd0'@'127.0.0.1';
  DROP USER IF EXISTS '_c86550f18ffb5bd0'@'%';
  FLUSH PRIVILEGES;
" 2>/dev/null || true

rm -rf sites/mysite.localhost

echo "==> [4/4] Creating clean new site mysite.localhost..."
bench new-site mysite.localhost \
  --force \
  --mariadb-root-password root \
  --admin-password admin

bench --site mysite.localhost set-config developer_mode 1
bench --site mysite.localhost install-app inventory_app
# Temporarily start Frappe redis services for migration
mkdir -p config/pids
redis_cache_temp=0
redis_queue_temp=0
if ! redis-cli -p 13000 ping >/dev/null 2>&1; then
  redis-server config/redis_cache.conf --daemonize yes
  redis_cache_temp=1
fi
if ! redis-cli -p 11000 ping >/dev/null 2>&1; then
  redis-server config/redis_queue.conf --daemonize yes
  redis_queue_temp=1
fi

bench --site mysite.localhost migrate
bench --site mysite.localhost clear-cache

echo "==> [5/5] Seeding RVTI sample data (warehouses, suppliers, customers, items)..."
bench --site mysite.localhost execute inventory_app.seed.run_full_seed

bench build --app inventory_app || true

# Stop temporary redis so bench start can manage its own instances via Procfile
if [ "$redis_cache_temp" -eq 1 ]; then
  redis-cli -p 13000 shutdown >/dev/null 2>&1 || true
fi
if [ "$redis_queue_temp" -eq 1 ]; then
  redis-cli -p 11000 shutdown >/dev/null 2>&1 || true
fi

echo "==> Starting Frappe Bench in background..."
nohup bench start > /tmp/frappe-bench.log 2>&1 </dev/null &
disown

echo "==================================================================="
echo "✅ SUCCESS: mysite.localhost has been rebuilt and started!"
echo "   Site URL: http://localhost:8000"
echo "   Sign In : Administrator / admin"
echo "==================================================================="

#!/usr/bin/env bash
set -euo pipefail

REPO_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
BENCH_DIR="/workspaces/frappe-bench"
BENCH_VENV="$HOME/.venvs/frappe-bench-cli"

echo "==> [1/6] Starting MariaDB & Redis services..."
sudo service mariadb start
sudo service redis-server start

echo "==> [2/6] Configuring MariaDB root credentials..."
sudo mariadb -e "ALTER USER 'root'@'localhost' IDENTIFIED BY 'root'; FLUSH PRIVILEGES;" 2>/dev/null || true
sudo mariadb -u root -proot -e "CREATE USER IF NOT EXISTS 'root'@'127.0.0.1' IDENTIFIED BY 'root'; GRANT ALL PRIVILEGES ON *.* TO 'root'@'localhost' WITH GRANT OPTION; GRANT ALL PRIVILEGES ON *.* TO 'root'@'127.0.0.1' WITH GRANT OPTION; FLUSH PRIVILEGES;" 2>/dev/null || true

echo "==> [3/6] Ensuring Yarn & Bench CLI are installed..."
if ! command -v yarn >/dev/null 2>&1; then
  sudo npm install --global yarn@1.22.22
fi

mkdir -p "$(dirname "$BENCH_VENV")"
if [ ! -x "$BENCH_VENV/bin/bench" ]; then
  python3 -m venv "$BENCH_VENV"
  "$BENCH_VENV/bin/pip" install --upgrade pip setuptools wheel
  "$BENCH_VENV/bin/pip" install frappe-bench
fi
export PATH="$BENCH_VENV/bin:$PATH"

if ! grep -q "$BENCH_VENV/bin" "$HOME/.bashrc" 2>/dev/null; then
  echo "export PATH=\"$BENCH_VENV/bin:\$PATH\"" >> "$HOME/.bashrc"
fi

echo "==> [4/6] Initializing Frappe Bench (v15) if needed..."
if [ ! -d "$BENCH_DIR" ]; then
  bench init --frappe-branch version-15 --python "$(which python3)" "$BENCH_DIR"
fi

echo "==> [5/6] Linking and installing inventory_app..."
mkdir -p "$BENCH_DIR/apps"
if [ -d "$BENCH_DIR/apps/inventory_app" ] && [ ! -L "$BENCH_DIR/apps/inventory_app" ]; then
  rm -rf "$BENCH_DIR/apps/inventory_app"
fi
ln -sfn "$REPO_DIR/inventory_app" "$BENCH_DIR/apps/inventory_app"

# Register in apps.txt
if [ -f "$BENCH_DIR/sites/apps.txt" ]; then
  sed -i 's/^frappeinventory_app$/frappe/' "$BENCH_DIR/sites/apps.txt"
  if ! grep -qx "inventory_app" "$BENCH_DIR/sites/apps.txt"; then
    if [ -s "$BENCH_DIR/sites/apps.txt" ] && [ "$(tail -c 1 "$BENCH_DIR/sites/apps.txt" | wc -l)" -eq 0 ]; then
      printf '\n' >> "$BENCH_DIR/sites/apps.txt"
    fi
    printf 'inventory_app\n' >> "$BENCH_DIR/sites/apps.txt"
  fi
fi

# Editable pip install
"$BENCH_DIR/env/bin/pip" install -e "$REPO_DIR/inventory_app"

echo "==> [6/6] Configuring site mysite.localhost..."
cd "$BENCH_DIR"
sed -i 's|^web:.*|web: bench --site mysite.localhost serve --port 8000|' Procfile
mkdir -p config/pids
redis_cache_started=0
redis_queue_started=0
cleanup_setup_redis() {
  if [ "$redis_cache_started" -eq 1 ]; then
    redis-cli -p 13000 shutdown >/dev/null 2>&1 || true
  fi
  if [ "$redis_queue_started" -eq 1 ]; then
    redis-cli -p 11000 shutdown >/dev/null 2>&1 || true
  fi
}
trap cleanup_setup_redis EXIT

if ! redis-cli -p 13000 ping >/dev/null 2>&1; then
  redis-server config/redis_cache.conf --daemonize yes
  redis_cache_started=1
fi
if ! redis-cli -p 11000 ping >/dev/null 2>&1; then
  redis-server config/redis_queue.conf --daemonize yes
  redis_queue_started=1
fi

need_new_site=0
if [ ! -d "sites/mysite.localhost" ]; then
  need_new_site=1
elif [ -f "sites/mysite.localhost/site_config.json" ]; then
  db_name="$(python3 -c "import json; print(json.load(open('sites/mysite.localhost/site_config.json')).get('db_name', ''))" 2>/dev/null || true)"
  if [ -z "$db_name" ] || ! mariadb -u root -proot -e "SELECT 1 FROM \`$db_name\`.tabSingles LIMIT 1;" >/dev/null 2>&1; then
    echo "Site folder exists but MariaDB tables are missing (container rebuilt). Recreating site..."
    if [ -n "$db_name" ]; then
      sudo mariadb -u root -proot -e "
        DROP DATABASE IF EXISTS \`$db_name\`;
        DROP USER IF EXISTS '$db_name'@'localhost';
        DROP USER IF EXISTS '$db_name'@'127.0.0.1';
        DROP USER IF EXISTS '$db_name'@'%';
        FLUSH PRIVILEGES;
      " 2>/dev/null || true
    fi
    rm -rf "sites/mysite.localhost"
    need_new_site=1
  fi
fi

if [ "$need_new_site" -eq 1 ]; then
  sudo mariadb -u root -proot -e "
    DROP DATABASE IF EXISTS \`_c86550f18ffb5bd0\`;
    DROP USER IF EXISTS '_c86550f18ffb5bd0'@'localhost';
    DROP USER IF EXISTS '_c86550f18ffb5bd0'@'127.0.0.1';
    DROP USER IF EXISTS '_c86550f18ffb5bd0'@'%';
    FLUSH PRIVILEGES;
  " 2>/dev/null || true

  bench new-site mysite.localhost \
    --force \
    --mariadb-root-password root \
    --admin-password admin
fi

bench --site mysite.localhost set-config developer_mode 1

if ! bench --site mysite.localhost list-apps | grep -qx "inventory_app"; then
  bench --site mysite.localhost install-app inventory_app
fi

bench --site mysite.localhost migrate
bench --site mysite.localhost clear-cache

echo "==> Seeding RVTI sample data (warehouses, suppliers, customers, items)..."
bench --site mysite.localhost execute inventory_app.seed.run_full_seed

bench build --app inventory_app || true

echo "==================================================================="
echo " Frappe and inventory_app are ready!"
echo " Site: http://localhost:8000 (mysite.localhost)"
echo " Sign in: Administrator / admin"
echo "==================================================================="

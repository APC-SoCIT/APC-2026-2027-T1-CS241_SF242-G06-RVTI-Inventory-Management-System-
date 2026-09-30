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
  if ! grep -qx "inventory_app" "$BENCH_DIR/sites/apps.txt"; then
    echo "inventory_app" >> "$BENCH_DIR/sites/apps.txt"
  fi
fi

# Editable pip install
"$BENCH_DIR/env/bin/pip" install -e "$REPO_DIR/inventory_app"

echo "==> [6/6] Configuring site mysite.localhost..."
cd "$BENCH_DIR"
if [ ! -d "sites/mysite.localhost" ]; then
  bench new-site mysite.localhost \
    --mariadb-root-password root \
    --admin-password admin \
    --no-mariadb-socket
fi

bench --site mysite.localhost set-config developer_mode 1

if ! bench --site mysite.localhost list-apps | grep -qx "inventory_app"; then
  bench --site mysite.localhost install-app inventory_app
fi

bench --site mysite.localhost migrate
bench --site mysite.localhost clear-cache
bench build --app inventory_app || true

echo "==================================================================="
echo " Frappe and inventory_app are ready!"
echo " Site: http://localhost:8000 (mysite.localhost)"
echo " Sign in: Administrator / admin"
echo "==================================================================="

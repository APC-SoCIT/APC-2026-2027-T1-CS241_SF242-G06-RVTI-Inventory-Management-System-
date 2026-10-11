#!/usr/bin/env bash
set -euo pipefail

BENCH_DIR="/workspaces/frappe-bench"
BENCH_VENV="$HOME/.venvs/frappe-bench-cli"
export PATH="$BENCH_VENV/bin:$PATH"

sudo service mariadb start
sudo service redis-server start

# Ensure site database user has permissions in MariaDB on startup
if [ -f "$BENCH_DIR/sites/mysite.localhost/site_config.json" ]; then
  python3 -c "
import json, subprocess
with open('$BENCH_DIR/sites/mysite.localhost/site_config.json') as f:
    cfg = json.load(f)
u, p = cfg['db_name'], cfg['db_password']
sql = f'CREATE DATABASE IF NOT EXISTS \`{u}\`; GRANT ALL PRIVILEGES ON \`{u}\`.* TO \'{u}\'@\'localhost\' IDENTIFIED BY \'{p}\'; GRANT ALL PRIVILEGES ON \`{u}\`.* TO \'{u}\'@\'127.0.0.1\' IDENTIFIED BY \'{p}\'; FLUSH PRIVILEGES;'
subprocess.run(['mariadb', '-u', 'root', '-proot', '-e', sql], check=True)
" 2>/dev/null || true
fi

if [ -d "$BENCH_DIR" ]; then
  if ! pgrep -f '[f]rappe.utils.bench_helper' >/dev/null; then
    cd "$BENCH_DIR"
    nohup bench start > /tmp/frappe-bench.log 2>&1 </dev/null &
    disown
    echo "Frappe bench started in background (log: /tmp/frappe-bench.log)."
  else
    echo "Frappe bench is already running."
  fi
else
  echo "Frappe bench directory not found at $BENCH_DIR. Run bash .devcontainer/setup.sh first."
fi

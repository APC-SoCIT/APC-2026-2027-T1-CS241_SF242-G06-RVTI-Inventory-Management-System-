#!/usr/bin/env bash
set -euo pipefail

BENCH_DIR="/workspaces/frappe-bench"
BENCH_VENV="$HOME/.venvs/frappe-bench-cli"
export PATH="$BENCH_VENV/bin:$PATH"

sudo service mariadb start
sudo service redis-server start

if [ -d "$BENCH_DIR" ]; then
  if ! pgrep -f '[f]rappe.utils.bench_helper' >/dev/null; then
    cd "$BENCH_DIR"
    nohup bench start > /tmp/frappe-bench.log 2>&1 </dev/null &
    echo "Frappe bench started in background (log: /tmp/frappe-bench.log)."
  else
    echo "Frappe bench is already running."
  fi
else
  echo "Frappe bench directory not found at $BENCH_DIR. Run bash .devcontainer/setup.sh first."
fi

"""Rewrites the 'permissions' of every RVTI DocType .json from RBAC_MATRIX in auth.py.

Run from the repo root after changing the matrix:
    python scripts/sync_doctype_permissions.py

Frappe only reloads a DocType on `bench migrate` when its "modified" date is newer,
so this script also bumps "modified" on the files it changes.
"""
import json
import os
import sys
import types
from datetime import datetime

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
APP = os.path.join(ROOT, "inventory_app")
DOCTYPE_DIR = os.path.join(APP, "inventory_app", "rvti_inventory_app", "doctype")

# auth.py imports frappe; we only need its constants here, so a stand-in is enough.
_frappe_stub = types.ModuleType("frappe")
_frappe_stub.whitelist = lambda **kwargs: (lambda func: func)
sys.modules.setdefault("frappe", _frappe_stub)
sys.path.insert(0, APP)
from inventory_app.auth import RBAC_MATRIX, permission_rows  # noqa: E402


def folder_for(doctype):
    return doctype.lower().replace(" ", "_")


def main():
    changed, pending = [], []
    for doctype in RBAC_MATRIX:
        folder = folder_for(doctype)
        path = os.path.join(DOCTYPE_DIR, folder, folder + ".json")
        if not os.path.exists(path):
            pending.append(doctype)
            continue
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
        rows = permission_rows(doctype)
        if data.get("permissions") == rows:
            continue
        data["permissions"] = rows
        data["modified"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S.%f")
        with open(path, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=1, ensure_ascii=False)
            f.write("\n")
        changed.append(doctype)
    print("Updated:", ", ".join(changed) or "nothing")
    print("Not built yet (skipped):", ", ".join(pending) or "none")


if __name__ == "__main__":
    main()

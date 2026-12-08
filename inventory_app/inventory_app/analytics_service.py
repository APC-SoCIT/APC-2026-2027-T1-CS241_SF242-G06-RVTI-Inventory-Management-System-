# Copyright (c) 2026, Reise Verkaufe Traders, Incorporated (RVTI)
# analytics_service.py — Backend Drill-Downs & Demand Forecasting
#
# Implements:
#   - Multi-level Drill-Downs: Category -> Item -> Books Ledger Movements,
#     Supplier -> Supplied Items & Receipts, Customer -> Sales Issues.
#   - Demand Forecasting: Moving Average, Weighted Moving Average,
#     Exponential Smoothing (SES), and Linear Trend regression.
#   - Strictly advisory (HITL): never mutates stock or approves orders.

import math
import re
from collections import defaultdict
from datetime import datetime, timedelta

import frappe


def _fget(obj, key, default=None):
    return obj.get(key, default) if isinstance(obj, dict) else getattr(obj, key, default)


def _require_analytics_access(*tabs):
    from inventory_app.auth import require_tab_access
    require_tab_access(*tabs, message="You do not have permission to access RVTI analytics.")


def _load_all_items():
    # Only request fields that exist on RVTI Item DocType schema (never select missing 'supplier' column)
    return frappe.get_all(
        "RVTI Item",
        fields=[
            "item_code", "item_name", "category", "unit", "current_stock",
            "reorder_level", "standard_cost", "moving_avg_cost", "unit_price",
            "estimated_selling_cost", "warehouse", "status",
        ],
        order_by="item_code ASC",
    )


def _load_item_supplier_map():
    """Derive item_code -> supplier mapping from Purchase Orders and Stock Entry Receipts."""
    sup_map = {}
    try:
        pos = frappe.get_all(
            "RVTI Purchase Order",
            filters={"status": ["in", ["Issued", "Completed", "Pending Approval"]]},
            fields=["name", "supplier"],
            order_by="creation DESC",
        ) or []
        for po in pos:
            if not isinstance(po, dict) or not po.get("supplier") or not po.get("name"):
                continue
            po_items = frappe.get_all(
                "RVTI Purchase Order Item",
                filters={"parent": po["name"]},
                fields=["item"],
            ) or []
            for pi in po_items:
                code = _fget(pi, "item", "")
                if code and code not in sup_map:
                    sup_map[code] = po["supplier"]
    except Exception:
        pass
    try:
        entries = frappe.get_all(
            "RVTI Stock Entry",
            filters={"entry_type": ["in", ["Receipt", "Material Receipt"]]},
            fields=["name", "supplier", "entry_type"],
            order_by="creation DESC",
        ) or []
        for entry in entries:
            if not isinstance(entry, dict) or not entry.get("supplier") or not entry.get("entry_type"):
                continue
            se_items = frappe.get_all(
                "RVTI Stock Entry Item",
                filters={"parent": entry["name"]},
                fields=["item"],
            ) or []
            for si in se_items:
                code = _fget(si, "item", "")
                if code and code not in sup_map:
                    sup_map[code] = entry["supplier"]
    except Exception:
        pass
    return sup_map


def _compute_item_lcnrv(it, supplier_map=None):
    qty = float(_fget(it, "current_stock", 0.0) or 0.0)
    cost = float(_fget(it, "moving_avg_cost") or _fget(it, "standard_cost") or 0.0)
    price = float(_fget(it, "unit_price") or 0.0)
    est_sell = float(_fget(it, "estimated_selling_cost") or 0.0)
    nrv = max(0.0, price - est_sell)
    carrying_unit = min(cost, nrv) if price > 0 else cost
    impaired = price > 0 and cost > nrv
    carrying_amount = round(qty * carrying_unit, 2)
    write_down = round(qty * (cost - nrv), 2) if impaired else 0.0
    code = _fget(it, "item_code", "")
    sup = _fget(it, "supplier", "") or (supplier_map or {}).get(code, "") or ""
    return {
        "item_code": code,
        "item_name": _fget(it, "item_name", ""),
        "category": _fget(it, "category", "Other") or "Other",
        "unit": _fget(it, "unit", "pcs"),
        "supplier": sup,
        "warehouse": _fget(it, "warehouse", "") or "",
        "current_stock": qty,
        "reorder_level": float(_fget(it, "reorder_level", 0.0) or 0.0),
        "unit_cost": round(cost, 4),
        "selling_price": round(price, 2),
        "estimated_selling_cost": round(est_sell, 2),
        "nrv": round(nrv, 2),
        "basis": "NRV (Impaired)" if impaired else "Cost (Moving Avg)",
        "carrying_amount": carrying_amount,
        "write_down": write_down,
        "is_low_stock": qty <= float(_fget(it, "reorder_level", 0.0) or 0.0),
    }


def _parse_books_logs(limit=500):
    """Parse structured fields from [RVTI Books] Error Log entries plus live Stock Entries / Invoices."""
    logs = frappe.get_all(
        "Error Log",
        filters={"title": ["like", "[RVTI Books]%"]},
        fields=["name", "title", "message", "creation"],
        order_by="creation DESC",
        limit=limit,
    ) or []
    entries = []
    seen_refs = set()
    for log in logs:
        msg = _fget(log, "message", "") or ""
        title = _fget(log, "title", "") or ""
        if not msg and not title:
            continue
        def _grab(label):
            m = re.search(rf"{label}:\s*([^\n|]+)", msg)
            return m.group(1).strip() if m else ""
        def _grab_num(label):
            m = re.search(rf"{label}:\s*₱?([\d,]+(?:\.\d+)?)", msg)
            return float(m.group(1).replace(",", "")) if m else 0.0

        item_raw = _grab("Item")
        m_code = re.search(r"\(([^)]+)\)\s*$", item_raw)
        item_code = m_code.group(1).strip() if m_code else ""
        date_str = _grab("Date") or str(_fget(log, "creation", ""))[:19]
        ref = _grab("Reference")
        if ref and item_code:
            seen_refs.add((ref, item_code))
        entries.append({
            "id": _fget(log, "name", ""),
            "title": title.replace("[RVTI Books] ", ""),
            "date": date_str[:10],
            "timestamp": date_str,
            "entry_type": _grab("Type"),
            "reference": ref,
            "item": item_raw,
            "item_code": item_code,
            "entity": _grab("Entity"),
            "qty_in": _grab_num("Qty In"),
            "qty_out": _grab_num("Qty Out"),
            "balance": _grab_num("Balance"),
            "unit_cost": _grab_num("Unit Cost"),
            "total_value": _grab_num("Total Value"),
        })

    # Include live RVTI Stock Entries (Material Issue / Receipt / Dispatch) if not already logged in Error Log
    try:
        stock_entries = frappe.get_all(
            "RVTI Stock Entry",
            filters={"status": "Submitted"},
            fields=["name", "entry_type", "posting_date", "supplier", "customer", "reference_doc"],
            order_by="posting_date DESC",
            limit=limit,
        ) or []
        for se in stock_entries:
            if not isinstance(se, dict) or "entry_type" not in se:
                continue
            etype = se.get("entry_type", "")
            is_in = etype in ("Receipt", "Material Receipt")
            is_out = etype in ("Issue", "Material Issue", "Dispatch")
            if not (is_in or is_out):
                continue
            se_items = frappe.get_all(
                "RVTI Stock Entry Item",
                filters={"parent": se["name"]},
                fields=["item", "item_name", "qty", "rate", "amount"],
            ) or []
            for row in se_items:
                code = _fget(row, "item", "")
                ref = se.get("reference_doc") or se["name"]
                if not code or (ref, code) in seen_refs:
                    continue
                qty = float(_fget(row, "qty", 0.0) or 0.0)
                rate = float(_fget(row, "rate", 0.0) or 0.0)
                val = float(_fget(row, "amount", 0.0) or (qty * rate))
                dt = str(se.get("posting_date") or "")[:10]
                entries.append({
                    "id": se["name"],
                    "title": f"{etype} | {ref}",
                    "date": dt,
                    "timestamp": dt,
                    "entry_type": etype,
                    "reference": ref,
                    "item": f"{_fget(row, 'item_name', code)} ({code})",
                    "item_code": code,
                    "entity": se.get("supplier") or se.get("customer") or "",
                    "qty_in": qty if is_in else 0.0,
                    "qty_out": qty if is_out else 0.0,
                    "balance": 0.0,
                    "unit_cost": rate,
                    "total_value": round(val, 2),
                })
    except Exception:
        pass

    return entries


# ──────────────────────────────────────────────────────────────────
# 1. DRILL-DOWNS
# ──────────────────────────────────────────────────────────────────

@frappe.whitelist()
def get_drill_down(dimension="category", key=None, date_from=None, date_to=None):
    """
    Multi-level drill-down across Category, Item, Supplier, and Customer dimensions.
    """
    _require_analytics_access("analytics", "ai")
    dim = str(dimension or "category").strip().lower()
    sup_map = _load_item_supplier_map()
    items = [_compute_item_lcnrv(it, supplier_map=sup_map) for it in _load_all_items()]
    ledger = _parse_books_logs(limit=500)

    if date_from:
        ledger = [e for e in ledger if e["date"] and e["date"] >= str(date_from)]
    if date_to:
        ledger = [e for e in ledger if e["date"] and e["date"] <= str(date_to)]

    if dim == "category":
        if not key:
            groups = defaultdict(lambda: {"category": "", "item_count": 0, "total_units": 0.0, "carrying_amount": 0.0, "write_down": 0.0, "low_stock_count": 0})
            for it in items:
                g = groups[it["category"]]
                g["category"] = it["category"]
                g["item_count"] += 1
                g["total_units"] += it["current_stock"]
                g["carrying_amount"] = round(g["carrying_amount"] + it["carrying_amount"], 2)
                g["write_down"] = round(g["write_down"] + it["write_down"], 2)
                if it["is_low_stock"]:
                    g["low_stock_count"] += 1
            rows = sorted(groups.values(), key=lambda x: x["carrying_amount"], reverse=True)
            return {"status": "success", "dimension": "category", "level": "summary", "rows": rows}

        cat_items = [it for it in items if it["category"].lower() == str(key).strip().lower()]
        return {
            "status": "success",
            "dimension": "category",
            "level": "items",
            "key": key,
            "count": len(cat_items),
            "rows": cat_items,
        }

    if dim == "item":
        if not key:
            return {"status": "error", "message": "Provide 'key' (item_code) to drill down into an item."}
        match = next((it for it in items if it["item_code"].lower() == str(key).strip().lower()), None)
        if not match:
            return {"status": "error", "message": f"Item '{key}' not found."}
        movements = [e for e in ledger if e["item_code"].lower() == match["item_code"].lower()]
        return {
            "status": "success",
            "dimension": "item",
            "level": "ledger",
            "key": match["item_code"],
            "item": match,
            "movement_count": len(movements),
            "movements": movements,
        }

    if dim == "supplier":
        if not key:
            groups = defaultdict(lambda: {"supplier": "", "item_count": 0, "total_units": 0.0, "carrying_amount": 0.0})
            for it in items:
                sup = it["supplier"] or "Unassigned"
                g = groups[sup]
                g["supplier"] = sup
                g["item_count"] += 1
                g["total_units"] += it["current_stock"]
                g["carrying_amount"] = round(g["carrying_amount"] + it["carrying_amount"], 2)
            return {"status": "success", "dimension": "supplier", "level": "summary", "rows": list(groups.values())}

        sup_items = [it for it in items if (it["supplier"] or "").lower() == str(key).strip().lower()]
        sup_logs = [e for e in ledger if (e["entity"] or "").lower() == str(key).strip().lower() and e["qty_in"] > 0]
        return {
            "status": "success",
            "dimension": "supplier",
            "level": "detail",
            "key": key,
            "items": sup_items,
            "receipts": sup_logs,
        }

    if dim == "customer":
        sales_logs = [e for e in ledger if e["qty_out"] > 0]
        if not key:
            groups = defaultdict(lambda: {"customer": "", "transactions": 0, "units_sold": 0.0, "total_value": 0.0})
            for e in sales_logs:
                cust = e["entity"] or "Walk-in / Unknown"
                g = groups[cust]
                g["customer"] = cust
                g["transactions"] += 1
                g["units_sold"] += e["qty_out"]
                g["total_value"] = round(g["total_value"] + e["total_value"], 2)
            return {"status": "success", "dimension": "customer", "level": "summary", "rows": sorted(groups.values(), key=lambda x: x["total_value"], reverse=True)}

        cust_logs = [e for e in sales_logs if (e["entity"] or "").lower() == str(key).strip().lower()]
        return {"status": "success", "dimension": "customer", "level": "detail", "key": key, "transactions": cust_logs}

    return {"status": "error", "message": f"Unsupported drill-down dimension '{dimension}'. Use category, item, supplier, or customer."}


# ──────────────────────────────────────────────────────────────────
# 2. DEMAND FORECASTING
# ──────────────────────────────────────────────────────────────────

def _forecast_series(series, method="auto"):
    """Compute next-day demand estimate from a chronological list of daily outbound quantities."""
    if not series:
        return 0.0, "baseline"
    n = len(series)
    chosen = (method or "auto").strip().lower()
    if chosen == "auto":
        chosen = "linear_trend" if n >= 4 else ("exponential_smoothing" if n >= 2 else "moving_average")

    if chosen == "moving_average":
        window = series[-min(7, n):]
        return sum(window) / len(window), "moving_average"

    if chosen == "weighted_moving_average":
        window = series[-min(7, n):]
        weights = list(range(1, len(window) + 1))
        return sum(v * w for v, w in zip(window, weights)) / sum(weights), "weighted_moving_average"

    if chosen == "exponential_smoothing":
        alpha = 0.35
        level = float(series[0])
        for val in series[1:]:
            level = alpha * float(val) + (1.0 - alpha) * level
        return level, "exponential_smoothing"

    if chosen == "linear_trend":
        xs = list(range(n))
        mean_x = sum(xs) / n
        mean_y = sum(series) / n
        denom = sum((x - mean_x) ** 2 for x in xs)
        if denom == 0:
            return mean_y, "moving_average"
        slope = sum((x - mean_x) * (y - mean_y) for x, y in zip(xs, series)) / denom
        intercept = mean_y - slope * mean_x
        pred = max(0.0, intercept + slope * n)
        return pred, "linear_trend"

    return sum(series) / n, "moving_average"


SUPPORTED_FORECAST_METHODS = ("auto", "moving_average", "weighted_moving_average", "exponential_smoothing", "linear_trend")


def _build_daily_series(day_map, today_dt=None, lookback_days=90):
    """Build a continuous daily demand series (filling 0.0 on zero-sale days) from first sale to today."""
    if not day_map:
        return []
    end_dt = (today_dt or datetime.now()).date()
    parsed_dates = []
    for ds in day_map:
        try:
            parsed_dates.append(datetime.strptime(ds[:10], "%Y-%m-%d").date())
        except Exception:
            continue
    if not parsed_dates:
        return [day_map[k] for k in sorted(day_map.keys())]
    start_dt = max(min(parsed_dates), end_dt - timedelta(days=lookback_days - 1))
    if start_dt > end_dt:
        start_dt = min(parsed_dates)
        end_dt = max(parsed_dates)
    total_days = max(1, (end_dt - start_dt).days + 1)
    return [float(day_map.get((start_dt + timedelta(days=offset)).strftime("%Y-%m-%d"), 0.0)) for offset in range(total_days)]


@frappe.whitelist()
def get_demand_forecast(item_code=None, horizon_days=30, method="auto", lookback_days=90):
    """
    Forecast item demand over `horizon_days` using historical outbound Books movements
    (or reorder-based baseline when no historical sales exist yet).
    Strictly advisory (HITL).
    """
    _require_analytics_access("analytics", "ai")
    chosen_method = str(method or "auto").strip().lower()
    if chosen_method not in SUPPORTED_FORECAST_METHODS:
        return {
            "status": "error",
            "message": f"Unsupported forecast method '{method}'. Use one of: {', '.join(SUPPORTED_FORECAST_METHODS)}.",
        }
    horizon = max(1, int(horizon_days or 30))
    lookback = max(7, int(lookback_days or 90))
    items = _load_all_items()
    if item_code:
        items = [it for it in items if _fget(it, "item_code", "").lower() == str(item_code).strip().lower()]
        if not items:
            return {"status": "error", "message": f"Item '{item_code}' not found."}

    cutoff = (datetime.now() - timedelta(days=lookback)).strftime("%Y-%m-%d")
    ledger = [e for e in _parse_books_logs(limit=1000) if e["qty_out"] > 0 and e["date"] and e["date"] >= cutoff]

    by_item_day = defaultdict(lambda: defaultdict(float))
    for e in ledger:
        if e["item_code"] and e["date"]:
            by_item_day[e["item_code"]][e["date"]] += e["qty_out"]

    now_dt = datetime.now()
    forecasts = []
    for it in items:
        code = _fget(it, "item_code", "")
        stock = float(_fget(it, "current_stock", 0.0) or 0.0)
        reorder = float(_fget(it, "reorder_level", 0.0) or 0.0)
        day_map = by_item_day.get(code, {})

        if day_map:
            series = _build_daily_series(day_map, today_dt=now_dt, lookback_days=lookback)
            avg_daily, method_used = _forecast_series(series, method=chosen_method)
            baseline_estimated = False
            confidence = "High" if len(day_map) >= 7 else "Medium"
        else:
            # Conservative baseline when no sales logs exist yet: reorder_level / 30 days
            avg_daily = round(reorder / 30.0, 4) if reorder > 0 else 0.0
            method_used = "reorder_baseline"
            baseline_estimated = True
            confidence = "Low (No Sales History)"

        avg_daily = round(max(0.0, avg_daily), 4)
        forecasted_demand = round(avg_daily * horizon, 2)
        safety_stock = round(max(reorder * 0.5, avg_daily * 7), 2)
        days_until_stockout = round(stock / avg_daily, 1) if avg_daily > 0 else None
        projected_reorder_date = (
            (datetime.now() + timedelta(days=max(0, math.floor((stock - reorder) / avg_daily)))).strftime("%Y-%m-%d")
            if avg_daily > 0 and stock > reorder
            else (datetime.now().strftime("%Y-%m-%d") if stock <= reorder else None)
        )
        recommended_order_qty = round(max(0.0, (forecasted_demand + safety_stock) - stock), 2)

        forecasts.append({
            "item_code": code,
            "item_name": _fget(it, "item_name", ""),
            "category": _fget(it, "category", ""),
            "current_stock": stock,
            "reorder_level": reorder,
            "avg_daily_demand": avg_daily,
            "horizon_days": horizon,
            "forecasted_demand": forecasted_demand,
            "safety_stock": safety_stock,
            "days_until_stockout": days_until_stockout,
            "projected_reorder_date": projected_reorder_date,
            "recommended_order_qty": recommended_order_qty,
            "method_used": method_used,
            "baseline_estimated": baseline_estimated,
            "confidence": confidence,
            "hitl_advisory": True,
        })

    forecasts.sort(key=lambda x: (x["days_until_stockout"] is None, x["days_until_stockout"] or 999999))
    return {
        "status": "success",
        "horizon_days": horizon,
        "method_requested": method,
        "count": len(forecasts),
        "forecasts": forecasts,
        "hitl_advisory": True,
    }


# ──────────────────────────────────────────────────────────────────
# 3. NON-MOVING & SLOW-MOVING INVENTORY MONITORING (SRS 1.2 & 1.4)
# ──────────────────────────────────────────────────────────────────

@frappe.whitelist()
def get_slow_non_moving_items(days_threshold=60, slow_daily_threshold=0.2, category=None):
    """
    Identify stocked items that have had zero sales ('Non-Moving') or very low
    outbound movement ('Slow-Moving') over the past `days_threshold` days.
    Returns PAS 2 carrying amounts tied up in stagnant stock (strictly advisory).
    """
    _require_analytics_access("analytics", "ai")
    window_days = max(1, int(days_threshold or 60))
    slow_rate = max(0.0, float(slow_daily_threshold or 0.2))
    cutoff = (datetime.now() - timedelta(days=window_days)).strftime("%Y-%m-%d")

    sup_map = _load_item_supplier_map()
    items = [_compute_item_lcnrv(it, supplier_map=sup_map) for it in _load_all_items()]
    if category:
        items = [it for it in items if it["category"].lower() == str(category).strip().lower()]

    sales_logs = [e for e in _parse_books_logs(limit=1000) if e["qty_out"] > 0]
    units_in_window = defaultdict(float)
    last_sale_date = {}

    for e in sales_logs:
        code = e["item_code"]
        if not code:
            continue
        dt = e["date"]
        if dt and (code not in last_sale_date or dt > last_sale_date[code]):
            last_sale_date[code] = dt
        if not dt or dt >= cutoff:
            units_in_window[code] += e["qty_out"]

    today_dt = datetime.now()
    rows = []
    for it in items:
        if it["current_stock"] <= 0:
            continue
        code = it["item_code"]
        sold = round(units_in_window.get(code, 0.0), 2)
        avg_daily = round(sold / window_days, 4)
        last_dt_str = last_sale_date.get(code)
        days_since = None
        if last_dt_str:
            try:
                days_since = (today_dt - datetime.strptime(last_dt_str[:10], "%Y-%m-%d")).days
            except Exception:
                days_since = None

        if sold == 0:
            movement_status = "Non-Moving"
        elif avg_daily <= slow_rate:
            movement_status = "Slow-Moving"
        else:
            movement_status = "Active"

        rows.append({
            **it,
            "units_sold_window": sold,
            "avg_daily_outflow": avg_daily,
            "last_sale_date": last_dt_str or "Never",
            "days_since_last_sale": days_since,
            "movement_status": movement_status,
        })

    priority = {"Non-Moving": 0, "Slow-Moving": 1, "Active": 2}
    rows.sort(key=lambda r: (priority.get(r["movement_status"], 9), -r["carrying_amount"]))

    non_moving = [r for r in rows if r["movement_status"] == "Non-Moving"]
    slow_moving = [r for r in rows if r["movement_status"] == "Slow-Moving"]
    tied_up_value = round(sum(r["carrying_amount"] for r in non_moving + slow_moving), 2)

    return {
        "status": "success",
        "days_threshold": window_days,
        "slow_daily_threshold": slow_rate,
        "non_moving_count": len(non_moving),
        "slow_moving_count": len(slow_moving),
        "total_stagnant_carrying_amount": tied_up_value,
        "count": len(rows),
        "items": rows,
        "hitl_advisory": True,
    }

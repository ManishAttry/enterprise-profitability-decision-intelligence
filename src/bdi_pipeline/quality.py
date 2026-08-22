"""Focused structural and business data-quality checks."""

from __future__ import annotations

import pandas as pd


def check_unique(frame: pd.DataFrame, columns: list[str]) -> bool:
    return bool(not frame.duplicated(columns).any())


def check_foreign_key(child: pd.DataFrame, child_key: str, parent: pd.DataFrame, parent_key: str) -> bool:
    return bool(child[child_key].dropna().isin(parent[parent_key].dropna()).all())


def quality_summary(tables: dict[str, pd.DataFrame]) -> dict[str, object]:
    tx = tables["transactions"]
    returns = tables["returns"]
    checks = {
        "transaction_id_unique": check_unique(tx, ["transaction_id"]),
        "positive_sale_quantities": bool(tx["quantity"].gt(0).all()),
        "non_negative_prices": bool(tx["unit_price"].ge(0).all()),
        "discount_range_valid": bool(tx["discount_pct"].between(0, 0.60).all()),
        "revenue_reconciles": bool(((tx["quantity"] * tx["unit_price"] * (1 - tx["discount_pct"]) - tx["net_revenue"]).abs() < 0.02).all()),
        "product_fk_valid": check_foreign_key(tx, "product_id", tables["products"], "product_id"),
        "customer_fk_valid": check_foreign_key(tx, "customer_id", tables["customers"], "customer_id"),
        "channel_fk_valid": check_foreign_key(tx, "channel_id", tables["channels"], "channel_id"),
        "return_units_logical": bool(returns.empty or returns["return_quantity"].gt(0).all()),
        "costs_non_negative": bool(tables["product_costs"]["unit_cost"].ge(0).all()),
    }
    return {
        "status": "pass" if all(checks.values()) else "fail",
        "checks": checks,
        "transaction_rows": int(len(tx)),
        "date_min": str(pd.to_datetime(tx["transaction_ts"]).min()),
        "date_max": str(pd.to_datetime(tx["transaction_ts"]).max()),
        "net_revenue": round(float(tx["net_revenue"].sum()), 2),
        "returned_units": int(returns["return_quantity"].sum()) if not returns.empty else 0,
    }

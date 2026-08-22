"""Deterministic demo core and related, relationship-driven business tables."""

from __future__ import annotations

import numpy as np
import pandas as pd

CHANNELS = pd.DataFrame([
    ("CH01", "Website", 0.022, 4.5, 0.055),
    ("CH02", "Marketplace", 0.115, 3.8, 0.085),
    ("CH03", "Mobile App", 0.018, 3.2, 0.045),
    ("CH04", "Phone", 0.012, 6.5, 0.065),
], columns=["channel_id", "channel_name", "fee_rate", "fulfillment_cost", "base_return_rate"])
CATEGORIES = np.array(["Home", "Gifts", "Office", "Kitchen", "Seasonal"])
COUNTRIES = np.array(["United Kingdom", "Germany", "France", "Netherlands", "Ireland"])
RETURN_REASONS = np.array(["Damaged", "Not as expected", "Wrong item", "Late delivery", "Changed mind"])


def make_demo_transactions(seed: int, rows: int, start_date: str, months: int) -> pd.DataFrame:
    """Generate a clearly synthetic transaction core with trend and seasonality."""
    rng = np.random.default_rng(seed)
    n_products, n_customers = max(80, rows // 100), max(400, rows // 20)
    products = np.array([f"P{i:05d}" for i in range(1, n_products + 1)])
    customers = np.array([f"C{i:06d}" for i in range(1, n_customers + 1)])
    start = pd.Timestamp(start_date)
    day_count = int((start + pd.DateOffset(months=months) - start).days)
    days = np.arange(day_count)
    dates = start + pd.to_timedelta(rng.choice(days, rows), unit="D")
    month = dates.month.to_numpy()
    seasonal = np.where(np.isin(month, [11, 12]), 1.35, np.where(np.isin(month, [1, 2]), 0.82, 1.0))
    quantity = np.maximum(1, rng.poisson(2.1 * seasonal)).astype(int)
    product_num = rng.integers(0, n_products, rows)
    base_price = 3.5 + (product_num % 25) * 1.8 + rng.lognormal(1.1, 0.45, rows)
    channel_id = rng.choice(CHANNELS["channel_id"], rows, p=[0.48, 0.25, 0.22, 0.05])
    discount = rng.choice([0, 0.05, 0.10, 0.15, 0.20], rows, p=[0.52, 0.17, 0.17, 0.10, 0.04])
    return pd.DataFrame({
        "invoice_id": [f"D{100000 + i // 3}" for i in range(rows)],
        "product_id": products[product_num],
        "product_name": [f"Demo {CATEGORIES[i % len(CATEGORIES)]} Product {i + 1}" for i in product_num],
        "customer_id": rng.choice(customers, rows),
        "country": rng.choice(COUNTRIES, rows, p=[0.72, 0.09, 0.08, 0.06, 0.05]),
        "transaction_ts": dates + pd.to_timedelta(rng.integers(8, 21, rows), unit="h"),
        "quantity": quantity,
        "unit_price": np.round(base_price, 2),
        "channel_id": channel_id,
        "discount_pct": discount,
        "source_type": "SYNTHETIC_DEMO",
        "is_return": False,
    }).sort_values("transaction_ts").reset_index(drop=True)


def enrich_source_transactions(frame: pd.DataFrame, seed: int) -> pd.DataFrame:
    """Assign deterministic synthetic channel and discount fields to public-source rows."""
    rng = np.random.default_rng(seed)
    result = frame.copy()
    result["channel_id"] = rng.choice(CHANNELS["channel_id"], len(result), p=[0.48, 0.25, 0.22, 0.05])
    result["discount_pct"] = rng.choice([0, 0.05, 0.10, 0.15, 0.20], len(result), p=[0.52, 0.17, 0.17, 0.10, 0.04])
    result["source_type"] = "UCI_ONLINE_RETAIL_II"
    return result


def build_business_tables(core: pd.DataFrame, seed: int) -> dict[str, pd.DataFrame]:
    """Build related costs, returns, marketing, budgets, inventory, and service tables."""
    rng = np.random.default_rng(seed + 101)
    tx = core.loc[~core["is_return"]].copy().reset_index(drop=True)
    tx.insert(0, "transaction_id", [f"T{i:08d}" for i in range(1, len(tx) + 1)])
    tx["order_date"] = pd.to_datetime(tx["transaction_ts"]).dt.normalize()
    tx["month"] = tx["order_date"].dt.to_period("M").astype(str)
    tx["gross_revenue"] = (tx["quantity"] * tx["unit_price"]).round(2)
    tx["net_revenue"] = (tx["gross_revenue"] * (1 - tx["discount_pct"])).round(2)

    product_rows = tx.sort_values("transaction_ts").drop_duplicates("product_id")[["product_id", "product_name"]].copy()
    product_rows["category"] = [CATEGORIES[i % len(CATEGORIES)] for i in range(len(product_rows))]
    category_cost = {"Home": .48, "Gifts": .42, "Office": .38, "Kitchen": .52, "Seasonal": .46}
    product_rows["cost_ratio"] = product_rows["category"].map(category_cost) + rng.normal(0, .025, len(product_rows))
    avg_price = tx.groupby("product_id")["unit_price"].mean()
    product_costs = product_rows[["product_id", "cost_ratio"]].copy()
    product_costs["unit_cost"] = (product_costs["product_id"].map(avg_price) * product_costs["cost_ratio"]).round(2).clip(lower=.05)
    product_costs["effective_from"] = tx["order_date"].min()
    product_costs = product_costs.drop(columns="cost_ratio")
    products = product_rows.drop(columns="cost_ratio")

    customers = tx.groupby("customer_id", as_index=False).agg(country=("country", "first"), first_purchase_date=("order_date", "min"))
    customers["acquisition_channel_id"] = rng.choice(CHANNELS["channel_id"], len(customers), p=[.42, .28, .25, .05])

    rate_map = CHANNELS.set_index("channel_id")["base_return_rate"]
    return_probability = tx["channel_id"].map(rate_map).to_numpy() * (1 + tx["discount_pct"].to_numpy() * 1.8)
    returned = rng.random(len(tx)) < return_probability
    returns = tx.loc[returned, ["transaction_id", "order_date", "quantity", "net_revenue", "channel_id"]].copy()
    returns.insert(0, "return_id", [f"R{i:07d}" for i in range(1, len(returns) + 1)])
    returns["return_date"] = returns["order_date"] + pd.to_timedelta(rng.integers(3, 31, len(returns)), unit="D")
    returns["return_quantity"] = [rng.integers(1, q + 1) for q in returns["quantity"]]
    returns["return_reason"] = rng.choice(RETURN_REASONS, len(returns), p=[.24, .31, .13, .12, .20])
    returns["refund_amount"] = (returns["net_revenue"] * returns["return_quantity"] / returns["quantity"]).round(2)
    returns["processing_cost"] = np.round(2.25 + .65 * returns["return_quantity"], 2)
    returns = returns.drop(columns=["order_date", "quantity", "net_revenue", "channel_id"])

    monthly = tx.groupby(["month", "channel_id"], as_index=False).agg(revenue=("net_revenue", "sum"), orders=("invoice_id", "nunique"), units=("quantity", "sum"))
    marketing = monthly.copy()
    marketing["marketing_spend"] = (marketing["revenue"] * marketing["channel_id"].map({"CH01": .07, "CH02": .10, "CH03": .09, "CH04": .035}) * rng.normal(1, .07, len(marketing))).round(2)
    marketing["campaign_id"] = "CMP-" + marketing["month"].str.replace("-", "") + "-" + marketing["channel_id"]
    marketing["impressions"] = (marketing["marketing_spend"] * rng.uniform(65, 110, len(marketing))).round().astype(int)
    marketing["clicks"] = (marketing["impressions"] * rng.uniform(.018, .045, len(marketing))).round().astype(int)
    marketing = marketing[["campaign_id", "month", "channel_id", "marketing_spend", "impressions", "clicks"]]

    budgets = monthly[["month", "channel_id", "revenue"]].copy()
    budgets["revenue_budget"] = (budgets["revenue"] * rng.normal(1.03, .045, len(budgets))).round(2)
    budgets["cogs_budget"] = (budgets["revenue_budget"] * .47).round(2)
    budgets["marketing_budget"] = (budgets["revenue_budget"] * budgets["channel_id"].map({"CH01": .07, "CH02": .10, "CH03": .09, "CH04": .035})).round(2)
    budgets["operating_cost_budget"] = (budgets["revenue_budget"] * .09).round(2)
    budgets = budgets.drop(columns="revenue")

    inv = tx.groupby(["month", "product_id"], as_index=False)["quantity"].sum().rename(columns={"quantity": "units_sold"})
    inv["opening_units"] = np.ceil(inv["units_sold"] * rng.uniform(1.15, 2.0, len(inv))).astype(int)
    inv["receipts_units"] = np.ceil(inv["units_sold"] * rng.uniform(.55, 1.05, len(inv))).astype(int)
    inv["closing_units"] = (inv["opening_units"] + inv["receipts_units"] - inv["units_sold"]).clip(lower=0)
    inv["stockout_flag"] = inv["closing_units"].eq(0)

    complaint_tx = tx.loc[tx["transaction_id"].isin(returns["transaction_id"]), ["transaction_id", "customer_id", "order_date"]]
    extra = tx.sample(n=min(max(1, len(tx) // 50), len(tx)), random_state=seed)[["transaction_id", "customer_id", "order_date"]]
    service = pd.concat([complaint_tx, extra]).drop_duplicates("transaction_id").reset_index(drop=True)
    service.insert(0, "case_id", [f"S{i:07d}" for i in range(1, len(service) + 1)])
    service["case_date"] = service["order_date"] + pd.to_timedelta(rng.integers(1, 15, len(service)), unit="D")
    service["case_type"] = rng.choice(["Return support", "Delivery", "Product query", "Complaint"], len(service), p=[.34, .25, .24, .17])
    service["resolution_hours"] = np.round(rng.gamma(2.2, 8, len(service)), 1)
    service["service_cost"] = np.round(3.5 + service["resolution_hours"] * .42, 2)
    service = service.drop(columns="order_date")

    return {"transactions": tx, "customers": customers, "products": products, "channels": CHANNELS.copy(), "product_costs": product_costs, "returns": returns, "marketing": marketing, "budgets": budgets, "inventory": inv, "service": service}

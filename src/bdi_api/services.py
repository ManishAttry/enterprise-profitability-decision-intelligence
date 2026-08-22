"""Artifact-backed, deterministic API services.

The module deliberately exposes model and data limitations rather than turning
notebook demonstrations into unsupported production claims.
"""

from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path

import joblib
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = ROOT / "data" / "processed"
ARTIFACT_DIR = ROOT / "artifacts"


class ResourceUnavailable(RuntimeError):
    """Raised when a required local artifact is absent or unreadable."""


def _read_json(name: str) -> dict:
    path = ARTIFACT_DIR / name
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ResourceUnavailable(f"Required artifact is unavailable: {name}") from exc


def readiness() -> tuple[bool, bool]:
    data = all((DATA_DIR / name).exists() for name in ("transactions.csv", "products.csv"))
    artifacts = all((ARTIFACT_DIR / name).exists() for name in (
        "churn_hist_gradient_boosting.joblib", "churn_model_metadata.json",
        "forecast_metadata.json", "scenario_metadata.json",
    ))
    return data, artifacts


@lru_cache(maxsize=1)
def _churn_resources():
    try:
        tx = pd.read_csv(DATA_DIR / "transactions.csv", parse_dates=["order_date"])
        model = joblib.load(ARTIFACT_DIR / "churn_hist_gradient_boosting.joblib")
    except (OSError, ValueError) as exc:
        raise ResourceUnavailable("Churn data or model artifact is unavailable") from exc
    return tx, model, _read_json("churn_model_metadata.json")


def score_churn(customer_id: str) -> dict:
    tx, model, metadata = _churn_resources()
    customer_id = customer_id.strip()
    customer_tx = tx.loc[tx["customer_id"] == customer_id].copy()
    if customer_tx.empty:
        raise KeyError(customer_id)

    as_of = tx["order_date"].max()
    orders = customer_tx.groupby("invoice_id", as_index=False).agg(
        order_date=("order_date", "min"),
        revenue=("net_revenue", "sum"),
        discount=("discount_pct", "mean"),
    )
    features = {
        "recency": int((as_of - orders["order_date"].max()).days),
        "frequency": int(orders["invoice_id"].nunique()),
        "monetary": float(orders["revenue"].sum()),
        "avg_discount": float(orders["discount"].mean()),
        "aov": float(orders["revenue"].mean()),
    }
    columns = metadata["features"]
    frame = pd.DataFrame([[features[name] for name in columns]], columns=columns)
    probability = float(model.predict_proba(frame)[0, 1])
    risk_band = "high" if probability >= 0.5 else "medium" if probability >= 0.2 else "low"
    source_types = sorted(customer_tx["source_type"].dropna().astype(str).unique())
    limitations = list(metadata.get("limitations", [])) + [
        "Model discrimination is near random on the current demo validation set; do not operationalize this score.",
        "Features are derived from prepared transaction history and the score is behavioral, not causal.",
    ]
    return {
        "customer_id": customer_id,
        "churn_probability": round(probability, 6),
        "risk_band": risk_band,
        "as_of_date": as_of.date().isoformat(),
        "features": features,
        "model_label": metadata["label"],
        "source_type": ",".join(source_types) or "UNKNOWN",
        "limitations": limitations,
    }


@lru_cache(maxsize=1)
def _forecast_series() -> pd.DataFrame:
    try:
        tx = pd.read_csv(DATA_DIR / "transactions.csv", parse_dates=["order_date"])
        products = pd.read_csv(DATA_DIR / "products.csv")
    except (OSError, ValueError) as exc:
        raise ResourceUnavailable("Forecast input data is unavailable") from exc
    merged = tx.merge(products[["product_id", "category"]], on="product_id", how="left")
    merged["month"] = merged["order_date"].dt.to_period("M").dt.to_timestamp()
    return merged.groupby(["category", "month"], as_index=False)["quantity"].sum()


def forecast(horizon_months: int, category: str | None) -> dict:
    series = _forecast_series()
    categories = sorted(series["category"].dropna().astype(str).unique())
    if category is not None:
        matches = [item for item in categories if item.casefold() == category.strip().casefold()]
        if not matches:
            raise KeyError(category)
        categories = matches

    final_month = series["month"].max()
    points = []
    for step in range(1, horizon_months + 1):
        target = final_month + pd.DateOffset(months=step)
        seasonal_month = target - pd.DateOffset(months=12)
        for item in categories:
            history = series.loc[series["category"] == item].set_index("month")["quantity"]
            value = float(history.get(seasonal_month, history.iloc[-1]))
            points.append({"month": target.strftime("%Y-%m"), "category": item, "forecast_units": value})

    metadata = _read_json("forecast_metadata.json")
    metric = metadata.get("metrics", {}).get("Seasonal naive", {}).get("WAPE")
    return {
        "method": "Seasonal naive (same category/month one year earlier)",
        "horizon_months": horizon_months,
        "forecasts": points,
        "validation": metadata["validation"],
        "benchmark_wape": metric,
        "warning": metadata["warning"],
    }


def scenario(name: str) -> dict:
    metadata = _read_json("scenario_metadata.json")
    assumptions = metadata["scenarios"][name]
    result = next(row for row in metadata["results"] if row["scenario"] == name)
    return {
        "scenario": name,
        "assumptions": assumptions,
        "revenue": round(float(result["revenue"]), 2),
        "contribution": round(float(result["contribution"]), 2),
        "contribution_margin_pct": round(float(result["cm_pct"]), 6),
        "contribution_change_vs_base": round(float(result["change_vs_base"]), 2),
        "warning": metadata["warning"],
    }

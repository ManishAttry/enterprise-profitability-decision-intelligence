"""Input normalization and output persistence for the retail pipeline."""

from __future__ import annotations

import re
from pathlib import Path

import pandas as pd

ALIASES = {
    "invoice": "invoice_id", "invoiceno": "invoice_id",
    "stockcode": "product_id", "description": "product_name",
    "quantity": "quantity", "invoicedate": "transaction_ts",
    "price": "unit_price", "unitprice": "unit_price",
    "customerid": "customer_id", "customer id": "customer_id",
    "country": "country",
}
REQUIRED = {"invoice_id", "product_id", "quantity", "transaction_ts", "unit_price"}


def _key(value: object) -> str:
    return re.sub(r"[^a-z0-9 ]", "", str(value).strip().lower())


def read_retail_source(path: str | Path) -> pd.DataFrame:
    """Read and normalize UCI Online Retail II-style CSV/workbook data."""
    source = Path(path)
    if source.suffix.lower() == ".csv":
        raw = pd.read_csv(source, encoding_errors="replace")
    elif source.suffix.lower() in {".xlsx", ".xls"}:
        sheets = pd.read_excel(source, sheet_name=None)
        raw = pd.concat(sheets.values(), ignore_index=True)
    else:
        raise ValueError("Raw source must be CSV, XLSX, or XLS")
    rename = {column: ALIASES.get(_key(column), _key(column).replace(" ", "_")) for column in raw.columns}
    frame = raw.rename(columns=rename)
    missing = REQUIRED.difference(frame.columns)
    if missing:
        raise ValueError(f"Source is missing required columns: {sorted(missing)}")
    for optional, default in {"product_name": "Unknown product", "customer_id": "GUEST", "country": "Unknown"}.items():
        if optional not in frame:
            frame[optional] = default
    frame["transaction_ts"] = pd.to_datetime(frame["transaction_ts"], errors="coerce")
    frame["quantity"] = pd.to_numeric(frame["quantity"], errors="coerce")
    frame["unit_price"] = pd.to_numeric(frame["unit_price"], errors="coerce")
    frame = frame.dropna(subset=["transaction_ts", "quantity", "unit_price", "invoice_id", "product_id"])
    frame["is_return"] = frame["quantity"].lt(0) | frame["invoice_id"].astype(str).str.upper().str.startswith("C")
    frame["quantity"] = frame["quantity"].abs().astype(int)
    frame = frame.loc[(frame["quantity"] > 0) & (frame["unit_price"] > 0)].copy()
    frame["customer_id"] = frame["customer_id"].fillna("GUEST").astype(str).str.replace(r"\.0$", "", regex=True)
    return frame.reset_index(drop=True)


def write_tables(tables: dict[str, pd.DataFrame], output_dir: str | Path) -> dict[str, dict[str, object]]:
    """Write tables as compact CSV files and return manifest metadata."""
    target = Path(output_dir)
    target.mkdir(parents=True, exist_ok=True)
    manifest: dict[str, dict[str, object]] = {}
    for name, frame in sorted(tables.items()):
        path = target / f"{name}.csv"
        frame.to_csv(path, index=False, date_format="%Y-%m-%d %H:%M:%S")
        manifest[name] = {"path": path.as_posix(), "rows": int(len(frame)), "columns": list(frame.columns), "bytes": path.stat().st_size}
    return manifest

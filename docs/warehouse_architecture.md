# PostgreSQL warehouse architecture

## Flow and grain

`pipeline CSVs -> raw (all text) -> clean (typed/validated) -> dw (star schema) -> governance (canonical economics) -> mart (decision views)`

- **raw** is a lossless landing layer whose columns exactly match the ten pipeline CSV headers.
- **clean** casts values and rejects duplicates, invalid ranges, broken keys, and impossible inventory identities.
- **dw** uses surrogate dimension keys. `fact_orders` is one transaction line; returns/cost/service are one-to-one with an order line; marketing and budget are month-channel; inventory is month-product.
- **governance** owns financial formulas. Dashboards should consume governed/mart views rather than rebuild measures.
- **audit** records loads and controls. `05_tests.sql` raises an exception on any failing row/check.

## Star schema

Dimensions: `dim_date`, `dim_customer`, `dim_product`, `dim_channel`. Facts: `fact_orders`, `fact_returns`, `fact_costs`, `fact_inventory`, plus justified `fact_marketing`, `fact_budget`, and `fact_service`. Natural identifiers are unique; facts have foreign keys and grain-level uniqueness. Date/customer/product/channel indexes support common filtering and joins.

## Management accounting policy

Revenue is discounted sales less refunds. Gross profit is revenue less full sold-unit COGS; returned inventory recovery is unknown, so COGS is conservatively not reversed. Contribution deducts fulfillment, channel fee, return processing, service, and marketing. Month-channel marketing is allocated to lines by their share of month-channel net revenue. This is a **management P&L**, not a statutory statement.

## Analytics catalog

- `v_management_pnl_monthly`, customer/product/channel profitability
- margin leakage waterfall and budget variance bridge
- simplified monthly product PVM (price on prior volume, volume at prior price, interaction residual)
- cohort retention and customer/product Pareto
- rolling anomaly signals and category root-cause candidates (association, not causality)

## Windows run

```bat
python -m bdi_pipeline.pipeline
set BDI_PG_DSN=postgresql://postgres:YOUR_PASSWORD@localhost:5432/bdi
python -m bdi_pipeline.warehouse_loader --data-dir data\processed
```

Create the database first if needed: `createdb -U postgres bdi`. The loader is rerunnable and rebuilds warehouse schemas. For smoke data use `--data-dir data\smoke`. Never commit credentials; use `BDI_PG_DSN`.

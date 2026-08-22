# Power BI Desktop build kit

This kit builds **exactly four core report pages**:

1. Executive P&L
2. Customer Growth
3. Product & Channel
4. Forecast & Scenarios

A `.pbix` is intentionally not fabricated: Power BI Desktop's proprietary model/report file cannot be reliably generated or validated with the repository's Python tooling. Instead, `tools/export_finance_bi.py` produces import-ready governed-equivalent CSVs in `artifacts/finance_bi/power_bi_extracts/`, a reconciliation JSON, and an Excel pack from the same economics logic.

## Refresh and import

```bat
python -m bdi_pipeline.pipeline
python tools\export_finance_bi.py
```

In Power BI Desktop choose **Get data > Text/CSV** and import all CSVs in `artifacts/finance_bi/power_bi_extracts/`. In Power Query:

- set IDs to Text;
- set dates/months to Date;
- set amounts/ratios to Decimal Number and quantities to Whole Number;
- disable load for `scenario_parameters` only if you instead create native What-if parameters;
- keep source paths parameterized with a `pExtractFolder` Text parameter for portability;
- use `fact_economics` as the governed line fact, not separately re-created report arithmetic.

For a database-connected version, replace CSV sources with PostgreSQL views `governance.v_order_line_economics`, `governance.v_monthly_kpis`, and the `mart.*` views. Preserve the same field names and reconcile before publishing.

## Model

Create single-direction, many-to-one relationships from facts to dimensions:

- `fact_economics[order_date]` (*) -> `dim_date[date]` (1), active
- `fact_economics[customer_id]` (*) -> `dim_customer[customer_id]` (1)
- `fact_economics[product_id]` (*) -> `dim_product[product_id]` (1)
- `fact_economics[channel_id]` (*) -> `dim_channel[channel_id]` (1)
- `fact_budget[month]` (*) -> `dim_date[date]` (1)
- `fact_budget[channel_id]` (*) -> `dim_channel[channel_id]` (1)
- `fact_forecast[month]` (*) -> `dim_date[date]` (1)
- `rls_channel_access[channel_id]` (*) -> `dim_channel[channel_id]` (1), enable security filter propagation from access to channel only for the demo role

Mark `dim_date` as the date table using `[date]`. Sort `month_name` by a month-number column if added. Hide technical IDs and raw additive columns from report view; expose explicit measures only. Avoid bidirectional relationships except the documented RLS path.

## Build order and acceptance

1. Import and type the extracts.
2. Create relationships and mark the date table.
3. Paste measures from `measures.dax` into a dedicated `_Measures` table.
4. Apply `theme.json`.
5. Build only the four pages specified in `report_blueprint.md`.
6. Configure drill-through, tooltips, slicer sync, scenario controls, and the demo RLS role.
7. Follow `reconciliation.md`; all core totals must match within £0.01 before publishing.

The forecast extract is a transparent seasonal-naive benchmark with an approximate 80% interval, not a production forecast. Scenarios are deterministic sensitivities, not predictions. The RLS setup is a demonstration, not enterprise identity integration.

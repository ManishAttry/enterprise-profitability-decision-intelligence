# Warehouse data dictionary

| Object | Grain / key | Important fields |
|---|---|---|
| `dim_date` | day / `date_key` YYYYMMDD | month, quarter, weekend |
| `dim_customer` | customer / surrogate key | natural ID, country, first purchase, cohort, acquisition channel |
| `dim_product` | product / surrogate key | natural ID, name, category, current unit cost |
| `dim_channel` | channel / surrogate key | fee rate, fulfillment cost per unit, base return rate |
| `fact_orders` | transaction line | invoice, dimensions, quantity, price, discount, gross/net revenue, source |
| `fact_returns` | returned transaction line | return date, units, reason, refund, processing cost |
| `fact_costs` | transaction line | COGS, fulfillment, channel fee |
| `fact_marketing` | month-channel | spend, impressions, clicks |
| `fact_budget` | month-channel | revenue, COGS, marketing, operating-cost budgets |
| `fact_inventory` | month-product | opening, receipts, sold, closing, stockout |
| `fact_service` | serviced transaction line | type, hours, service cost |

Monetary values use project currency (the source has no FX-normalized currency field). Dates are local business dates; timestamps are timezone-naive because the pipeline source does not provide a reliable timezone. Synthetic fields and their limits are documented in `synthetic_data_assumptions.md`.

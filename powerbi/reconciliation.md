# Power BI reconciliation and release control

Run `python tools\export_finance_bi.py` before each Desktop refresh. The authoritative export controls are in `artifacts/finance_bi/power_bi_extracts/reconciliation_totals.json`.

## Unfiltered control cards

Create a temporary control visual with:

- Revenue
- Refunds
- COGS
- Gross Profit
- Marketing
- Fulfillment
- Channel Fees
- Return Processing Cost
- Service Cost
- Contribution Margin
- Orders and economics row count

With all report filters cleared, compare those cards to the JSON and to the **Controls & Definitions** workbook sheet. Currency tolerance is £0.01; counts must match exactly. Then repeat by month and channel against the Excel Monthly P&L / Budget vs Actual sheets.

## Required checks

1. `Revenue = net_revenue - refunds` at line aggregation.
2. `Gross Profit = Revenue - COGS`.
3. `Contribution Margin = Gross Profit - marketing - fulfillment - channel fees - return processing - service`.
4. Weighted margin percentages use `DIVIDE(total margin, total revenue)`; never average row percentages.
5. Budget relationships filter by month and channel without duplication.
6. Total marketing allocated in economics equals source monthly-channel marketing.
7. RLS users see only mapped channels, and an unmapped user sees no rows.
8. Forecast and scenario visuals remain explicitly labeled benchmark/sensitivity.

## Common causes of mismatch

- DateTime values not converted to Date before relationships.
- A many-to-many or bidirectional relationship duplicating budget rows.
- Implicit sums mixed with explicit governed measures.
- Refunds filtered by return date in one output but order date in another; this model recognizes refund economics against the originating order line.
- Rounding performed before aggregation.

Do not publish until differences are explained and the release checklist is signed off. Save the final Desktop file manually; no repository tool claims to generate a validated `.pbix`.

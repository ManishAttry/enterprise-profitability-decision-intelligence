# Reconciliation and control checklist

## Each refresh

1. Preserve the pipeline `manifest.json`, seed, source label, row counts, and min/max dates.
2. Run the loader; require `audit.etl_run.status = 'PASS'`.
3. Review every row in `audit.test_result`; zero failures is mandatory.
4. Reconcile raw sales count and `SUM(net_revenue)` to `dw.fact_orders` (automated).
5. Reconcile governed revenue to order net revenue less refunds (automated).
6. Reconcile refunds (`fact_returns.refund_amount`), sold units/returned units, COGS (`fact_costs`), marketing (`fact_marketing`), service cost, and contribution margin to exported BI control cards.
7. In Power BI, use governed views and compare Revenue, Gross Profit, Contribution Margin, refunds, COGS, and row count with SQL totals under identical date filters.
8. Explain differences before publishing; never use rounding or filter differences as an unexplained plug.

## Control queries

```sql
SELECT status,message FROM audit.etl_run ORDER BY run_id DESC LIMIT 1;
SELECT * FROM audit.test_result WHERE run_id=(SELECT max(run_id) FROM audit.etl_run);
SELECT sum(net_revenue) sales_before_refunds FROM dw.fact_orders;
SELECT sum(refund_amount) refunds FROM dw.fact_returns;
SELECT sum(revenue) revenue,sum(cogs) cogs,sum(contribution_margin) contribution FROM governance.v_order_line_economics;
```

Freshness intentionally fails when the newest transaction is over 120 days old. Historical portfolio data will therefore report a visible freshness exception; if accepted for a static snapshot, document the waiver rather than deleting the control.

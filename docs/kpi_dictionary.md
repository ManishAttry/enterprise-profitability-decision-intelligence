# Governed KPI dictionary

Canonical source: `governance.v_order_line_economics` and `governance.v_monthly_kpis`. DAX assumes a Power BI table named `Economics`; format ratios as percentages.

| KPI | Business/math definition and SQL | DAX | Grain / caveat |
|---|---|---|---|
| Revenue | Discounted sales less refunds: `SUM(net_revenue-refund_amount)` | `Revenue = SUM(Economics[revenue])` | Additive line/month; refunds recognized against originating line economics |
| Gross profit | `SUM(revenue-cogs)` | `Gross Profit = [Revenue]-SUM(Economics[cogs])` | COGS is not reversed for returns because recoverability is unknown |
| Gross margin % | `SUM(gross_profit)/NULLIF(SUM(revenue),0)` | `Gross Margin % = DIVIDE([Gross Profit],[Revenue])` | Weighted ratio, never average row percentages |
| Contribution margin | Revenue less COGS, fulfillment, channel fees, return processing, service, allocated marketing | `Contribution Margin = SUM(Economics[contribution_margin])` | Management, not statutory profit |
| Contribution margin % | `SUM(contribution_margin)/NULLIF(SUM(revenue),0)` | `Contribution Margin % = DIVIDE([Contribution Margin],[Revenue])` | Weighted ratio |
| CAC | Month-channel acquisition marketing / customers whose first purchase month and acquisition channel match: `marketing_spend/NULLIF(new_customers,0)` | `CAC = DIVIDE(SUM(Marketing[marketing_spend]),[New Customers])` | Attribution is synthetic; blank when no acquisitions |
| Repeat rate | Customers with >=2 distinct invoices / purchasing customers in selected period | `Repeat Rate = DIVIDE(COUNTROWS(FILTER(VALUES(Economics[customer_id]),CALCULATE(DISTINCTCOUNT(Economics[invoice_id]))>=2)),DISTINCTCOUNT(Economics[customer_id]))` | Period-sensitive denominator |
| Cohort retention | Active customers in cohort month N / original cohort size; SQL `mart.v_cohort_retention` | `Retention % = DIVIDE(SUM(Cohort[active_customers]),SUM(Cohort[cohort_size]))` | Purchase activity, not subscription retention |
| Return rate | `SUM(return_quantity)/SUM(quantity)` | `Return Rate = DIVIDE(SUM(Economics[return_quantity]),SUM(Economics[quantity]))` | Unit-based; line view may expose null return quantity as zero in BI |
| CLV (planning proxy) | Customer historical contribution / observed tenure months × 12-month horizon; apply scenario retention/discount separately | `CLV 12M Proxy = DIVIDE([Contribution Margin],[Observed Months])*12` | Directional proxy, not a realized asset; sensitivity required |
| Churn | No purchase for 90 days as of dataset max date: `max_date-max(customer_order_date)>90` | `Churned = IF(DATEDIFF(MAX(Economics[full_date]),CALCULATE(MAX(Economics[full_date]),ALLEXCEPT(Economics,Economics[customer_id])),DAY)>90,1,0)` | 90-day rule must be revalidated against purchase cadence |

PVM uses prior-month product price and quantity. Price effect = `(P1-P0)*Q0`; volume = `(Q1-Q0)*P0`; interaction/mix residual = `(P1-P0)*(Q1-Q0)`. It is a transparent simplified bridge, not a corporate multi-level mix model.

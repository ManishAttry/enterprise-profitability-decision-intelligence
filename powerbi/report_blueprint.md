# Four-page report blueprint

Use a 16:9 canvas, a 12-column alignment grid, one title band, one compact slicer band, and no hidden fifth report page. Native report-page tooltips may be created only if kept hidden and clearly treated as supporting tooltip pages rather than core navigation pages.

## 1 — Executive P&L

**Question:** Are growth and margin on plan, and where is value leaking?

- Slicers: Date, Channel, Category; sync Date and Channel across all pages.
- KPI row: Revenue, Gross Profit, Gross Margin %, Contribution Margin, Contribution Margin %, CAC, Return Rate.
- Combo chart: Revenue and Revenue Budget by month; variance as columns or tooltip.
- Line chart: Contribution Margin and Budget Contribution by month.
- Waterfall: Revenue, COGS, Marketing, Fulfillment, Channel Fees, Return Processing, Service Cost, Contribution Margin. Use explicit measures; costs shown as negative.
- Matrix: P&L lines by month with Actual, Budget, Variance, Variance %. Apply red/amber/green formatting but label cost-variance direction clearly.
- Tooltip: current value, prior month, YoY %, budget and variance.

## 2 — Customer Growth

**Question:** Which customer groups create durable contribution and require action?

- Slicers: Date, Acquisition Channel, Country.
- KPI row: New Customers, Repeat Customers, Repeat Rate, Churn Rate 90D, CAC, CLV 12M Proxy.
- Cohort heatmap: cohort month rows, month number columns, retention %. If a database cohort view is unavailable, derive the cohort table in Power Query before publication; do not infer retention from revenue.
- RFM/segment scatter: customer Revenue vs Contribution Margin, size Orders, legend profitability/RFM segment. The governed CSV supports profitability segment; enrich with notebook RFM output if exported.
- Ranked table: customer, contribution, CLV proxy, last purchase, churn risk (from `artifacts/churn_test_predictions.csv` if joined safely by customer). Label model risk as predictive and non-causal.
- Drill-through target on the same page: configure customer ID as drill-through field and use a bookmark-controlled detail panel to avoid a fifth core page.

## 3 — Product & Channel

**Question:** Which products and channels grow profitably, and which leak margin?

- Slicers: Date, Channel, Category, Product.
- KPI row: Revenue, Gross Margin %, Contribution Margin, Return Rate, Discount Rate.
- Product matrix: product/category with Revenue, Gross Profit, Contribution Margin, CM %, Return Rate, Discount Rate; use data bars and exception icons.
- Channel small multiples or clustered bars: Revenue and Contribution Margin by Channel.
- Scatter: product Revenue vs Contribution Margin %, size Units, color Return Rate.
- Pareto: products sorted by contribution with cumulative contribution %. Build a rank/cumulative measure if using the database mart, or calculate in Power Query from the product aggregate.
- Drill-through field: Product ID with a bookmark detail panel containing monthly trend and leakage components.

## 4 — Forecast & Scenarios

**Question:** What could happen next, and which controllable assumptions matter most?

- Slicers: Category/Channel where forecast grain supports them; Scenario selector for Base/Upside/Downside.
- KPI row: Forecast Units, Scenario Revenue, Scenario Contribution, Scenario CM %, Scenario Contribution Impact.
- Forecast line: actual Units plus Forecast Units and Lower/Upper 80 bands. State that the supplied extract is a seasonal-naive benchmark and the interval is approximate.
- Model comparison: use values from `artifacts/forecast_metadata.json` (MAE and WAPE by model); lowest error is preferred, not automatically production-ready.
- Scenario comparison: Revenue, Contribution, CM % for Base/Upside/Downside from `scenario_results.csv`.
- What-if controls: optional Price, Volume, Unit Cost, Marketing and Return percentage parameters (suggested range -20 to +20, increment 1). Display What-if Contribution and Impact.
- Decision card: conditional narrative such as protect margin when impact is negative; label as rule-based guidance, not optimization or causality.

## UX and interactions

- Currency: £#,0; percentages: 0.0%; counts: #,0. Show £k/£m display units only when titled.
- Use navy for actual, light blue for budget, teal for favorable, orange/red for exceptions, gray for reference.
- Titles should state the question answered. Add an info icon/text box with governed KPI definitions.
- Disable interactions that create misleading cross-highlighting; keep slicer effects predictable.
- Use accessible alt text, tab order, high contrast, and no color-only meaning.
- Default landing page: Executive P&L. Use four navigation buttons only.

## Simple RLS demonstration

Import `rls_channel_access.csv`. Create role `Channel Manager Demo` with this table filter:

```DAX
rls_channel_access[user_principal_name] = USERPRINCIPALNAME()
```

Relate access to `dim_channel`, then channel to both facts. Test with **View as > Other user** using the two demo principals in the CSV and confirm each sees one channel. Replace demo principals and mapping with governed identities before any real deployment. This demonstrates filter design only; it is not enterprise identity integration.

# Interview walkthrough

## Three-minute demo

1. **Problem (20s):** management must allocate scarce budget while protecting contribution, retention, and service levels.
2. **Architecture (20s):** show `docs/architecture.md`: source/demo data -> pipeline -> PostgreSQL governed layer -> notebooks/models -> API -> Excel/Power BI.
3. **Finance (35s):** open the Executive P&L design and explain revenue, gross profit, contribution margin, budget variance, and margin leakage.
4. **Customers (30s):** explain time-based churn validation and why ROC-AUC near 0.51 means “do not deploy,” not “hide the result.”
5. **Forecast (25s):** compare rolling-origin WAPE and explain why seasonal naive remains champion at 11.11%.
6. **Decision (30s):** show expected-value retention logic; distinguish risk from incremental uplift; explain why zero selected customers can be the economically correct result.
7. **Scenarios (20s):** show upside/base/downside as sensitivity guardrails, not predictions.

## Questions and concise answers

### SQL and data

- **Why PostgreSQL?** Strong constraints, analytical SQL, window functions, and a realistic BI connection without unnecessary platform complexity.
- **Why a star schema?** It separates measurable events from descriptive dimensions, gives measures a clear grain, and simplifies Power BI relationships.
- **Why layers?** Raw preserves ingestion, clean enforces types, `dw` conforms dimensions/facts, `mart` serves analyses, and `governance` centralizes KPIs.
- **How is contribution calculated?** Net revenue minus defined product and variable costs; it is management contribution, not statutory profit.
- **Why window functions?** They support rankings, running totals, period comparisons, cohorts, and Pareto analysis without losing row context.

### Power BI and finance

- **Measure versus calculated column?** Measures compute at query/filter context and avoid storing repeated values; columns are reserved for row-level attributes.
- **How is RLS handled?** A documented channel-access demonstration propagates a security filter; it is not enterprise identity integration.
- **How do you reconcile?** The same governed economics feed SQL/exports, and core totals must match within £0.01 before publication.
- **Gross versus contribution margin?** Gross margin deducts COGS; contribution also deducts defined variable marketing, fulfillment, returns, channel, and service costs.

### ML and forecasting

- **Why logistic regression first?** It is an interpretable baseline that reveals whether complexity adds value.
- **Why time-based splits?** They reproduce the real task: predict future behavior using only past information.
- **Why PR-AUC?** It is informative when churn positives are relatively uncommon and focuses on positive-class quality.
- **Why calibration?** A decision model needs probabilities that correspond to observed rates, not only rankings.
- **Why seasonal naive?** It is transparent and, in this recorded backtest, beats ETS and gradient boosting.
- **Why WAPE?** It expresses aggregate absolute error relative to actual demand and is interpretable for planning, while still requiring segment checks.

### Optimization and engineering

- **Why not target highest churn?** Risk is not treatment effect; expected incremental contribution also needs uplift, future contribution, cost, capacity, and eligibility.
- **Why FastAPI?** Typed contracts and generated OpenAPI documentation make model behavior testable and easy to demonstrate in Postman.
- **Why Docker?** It packages FastAPI and PostgreSQL reproducibly; it does not replace notebooks, local development, Power BI Desktop, or project files.
- **What would production require?** Real data, migrations, authentication, TLS, secret management, monitoring, drift/calibration checks, experiments, backups, and a model release process.

## Strong closing line

“I built the project to show decision discipline: governed metrics, benchmark-first models, economic optimization, and the willingness to recommend no action when evidence is weak.”

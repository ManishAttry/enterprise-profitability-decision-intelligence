# Limitations and responsible-use boundaries

## Data

- The current recorded run uses a **synthetic transaction core** because no local UCI Online Retail II file was supplied; the financial/business layer is also synthetic.
- Generated relationships are plausible planning assumptions, not observed company behavior.
- Twenty-four months is short for robust seasonality, regime changes, and long-horizon validation.
- Customer demographics, protected attributes, web events, experiments, cash timing, supplier constraints, and complete operational capacity are unavailable.

## Finance and BI

- The P&L is a management contribution view, not a statutory statement or cash-flow statement.
- Cost allocation, returns, marketing, budget, fulfillment, service, and channel economics are generated assumptions.
- Scenario outputs are deterministic comparative statics; they do not estimate elasticity or causality.
- A Power BI build kit is supplied, but no fabricated `.pbix` or unverified screenshot is presented.

## Models and decisions

- Forecast metrics reflect generated seasonality and may not transfer to real demand.
- Churn discrimination is near random and does not support deployment.
- Churn probability is not incremental treatment effect.
- Retention uplift, intervention costs, and future contribution are assumptions; realized ROI requires a randomized experiment.
- No protected attributes means no meaningful fairness audit can be claimed.
- Drift, calibration decay, service-level performance, and live operational failure modes have not been observed.

## Engineering and security

- Compose is a reproducible single-host demo, not a highly available production topology.
- Demo startup recreates schemas and must not target a shared database.
- Compose defaults are non-secret local conveniences. Real deployments must inject strong credentials, use TLS, least privilege, backups, migrations, vulnerability scanning, monitoring, and rate/auth controls.
- The API is intentionally unauthenticated for local demonstration and must not be exposed publicly as-is.

## Communication rule

Use terms such as *synthetic*, *recorded backtest*, *scenario*, *associated with*, and *expected under assumptions*. Do not describe outputs as audited results, causal lift, actual cash flow, or realized business impact.

# Five-slide executive deck source

## Slide 1 — Business problem and objective

**Question:** How should a multi-channel consumer business allocate budget and manage products/customers to maximize contribution while protecting retention and service?

- One governed view across finance, customer, product, channel, and planning.
- Decision rule: act only when evidence reconciles and expected value survives downside sensitivity.
- Current evidence is a reproducible synthetic demo, not audited company performance.

## Slide 2 — Profitability and margin leakage

- Base scenario: revenue 1,392,253.61; contribution 454,023.43; contribution margin 32.61%.
- Management P&L traces revenue -> COGS -> gross profit -> variable costs -> contribution.
- Focus management review on cost, returns, fulfillment, marketing, service, and channel-fee leakage.
- Validate actual priorities from governed channel/product marts before reallocating budget.

## Slide 3 — Customer, product, and channel decisions

- Use contribution—not revenue alone—to rank products, channels, and customers.
- Churn classifiers show near-random discrimination (ROC-AUC about 0.51); targeting is not justified.
- Protected attributes are unavailable, so no fairness claim is made.
- Recommendation: improve data and run a controlled retention pilot.

## Slide 4 — Forecast, churn, and optimization

- Seasonal naive is forecast champion: WAPE 11.11% versus ETS 12.54% and gradient boosting 13.84%.
- Retention policy selected zero customers and zero spend under current assumptions.
- This is a valid outcome: probability is not incremental response and negative expected value should not consume budget.

## Slide 5 — Decision, impact range, risks, next steps

- **Decision:** retain benchmark forecast; do not deploy churn; prioritize measurement and experimentation.
- **Sensitivity:** upside contribution 524,823.39 (+70,799.97 vs base); downside 309,822.15 (-144,201.27).
- **Risks:** synthetic economics, short history, no causal uplift, model drift, unverified live operations.
- **Next:** replace demo data, reconcile BI, run randomized retention holdout, promote models only after evidence gates.

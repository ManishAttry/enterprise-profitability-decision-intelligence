# Executive decision memo

## Situation

Management needs a defensible way to allocate marketing and retention budget across customers, products, and channels while protecting contribution margin. The repository demonstrates the complete decision path, but its current recorded run uses a deterministic synthetic transaction core and synthetic finance assumptions.

## Analysis

The governed management P&L defines contribution consistently across SQL, Excel, and the Power BI build kit. In the recorded base scenario, revenue is 1,392,253.61 and contribution is 454,023.43 (32.61%). Scenario sensitivity ranges from 524,823.39 contribution in upside to 309,822.15 in downside. These values show mechanics and exposure; they are not predictions.

Forecasting was evaluated with rolling origins. Seasonal naive produced the best recorded WAPE at 11.11%, ahead of ETS (12.54%) and histogram gradient boosting (13.84%). The simpler model should remain champion.

Churn models used a time-based held-out cutoff and only prior behavior. Both models have ROC-AUC near 0.51, which is insufficient for targeting. The expected-value retention policy selected no customers and spent none of the 500 demo budget under current assumptions. This is preferable to funding negative-value actions.

## Decision

1. Retain seasonal naive as the planning benchmark.
2. Do not operationalize churn scoring or retention targeting.
3. Use governed contribution views to identify margin-review priorities after reconciliation.
4. Invest the next analytical cycle in real-data onboarding and a randomized retention pilot.

## Financial impact

No realized impact is claimed. Under synthetic scenario assumptions, upside adds 70,799.97 contribution versus base and downside removes 144,201.27. The asymmetry supports downside controls, but budget should not move until real data and scenario assumptions are approved.

## Risks

Synthetic costs and behaviors may not represent a real business; two years is a short forecast history; churn risk is not causal uplift; cost allocation and capacity are assumed; live calibration, drift, privacy, fairness, availability, and security have not been validated.

## Next steps

- Sign off KPI definitions and reconcile SQL/Excel/Power BI.
- Replace demo inputs with governed transaction and cost sources.
- Define experiment eligibility, treatment, holdout, capacity, and success metrics.
- Re-estimate forecast/churn models over multiple temporal cycles.
- Deploy only after security, monitoring, migration, backup, and model-release gates pass.

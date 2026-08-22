# Decision and recommendation summary

## Decision question

How should management allocate budget and manage customers, products, and channels to improve contribution margin without overstating uncertain churn or demand signals?

## Evidence-based recommendation

1. **Protect the measurement foundation first.** Use governed contribution-margin definitions and reconcile SQL, Excel, and Power BI before changing budgets.
2. **Keep seasonal naive as the forecast benchmark.** It has the best recorded rolling-origin WAPE (11.11%) on the demo data. Complexity has not earned promotion.
3. **Do not deploy churn targeting.** ROC-AUC is approximately 0.51, and the selected boosting model identifies no positives at the diagnostic 0.5 threshold.
4. **Run a treatment/control retention pilot.** The current expected-value policy selects no customers under recorded assumptions. Estimate incremental uplift rather than equating churn risk with response.
5. **Use upside/downside scenarios as guardrails.** Recorded contribution ranges from 309,822.15 downside to 524,823.39 upside, versus 454,023.43 base, but these are synthetic sensitivities rather than predictions.

## Management action plan

- **Now:** sign off KPI definitions, reconcile totals, and review margin leakage by channel/product.
- **Next 30 days:** replace demo inputs with governed real data; establish forecast and churn baselines by time period and segment.
- **Next 60 days:** design a randomized retention pilot with eligibility, budget, capacity, and holdout rules.
- **Next 90 days:** promote only models that beat benchmarks and pass calibration, stability, privacy, and economic-value gates.

## Decision gates

A recommendation is actionable only if its data is current, KPI totals reconcile, expected value remains positive in downside sensitivity, operational capacity exists, and assumptions are recorded. Otherwise the correct recommendation is no action or further measurement.

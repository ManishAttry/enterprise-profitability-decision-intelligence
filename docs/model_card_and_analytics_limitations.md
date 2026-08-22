# Model card and analytics limitations

## Scope

The analytics stage uses the deterministic `SYNTHETIC_DEMO` pipeline output when no local UCI source is supplied. Outputs demonstrate reproducible methods; they are not audited company results or deployment-ready decisions.

## Demand forecasting

- **Target/grain:** monthly units by category.
- **Validation:** expanding rolling-origin evaluation over the final six months per category.
- **Models:** seasonal naive, additive ETS, and lag-feature `HistGradientBoostingRegressor`.
- **Leakage controls:** lags and rolling means are shifted; no future observations enter training features.
- **Current result:** seasonal naive WAPE 11.1%, ETS 12.5%, HistGradientBoosting 13.8% on synthetic data. The simplest benchmark wins and should remain the candidate until more history supports a different conclusion.
- **Limitations:** only 24 months, five synthetic categories, generated seasonality, no real promotions or exogenous drivers. Metrics do not imply real-world forecast performance.

## Churn model

- **Label:** no purchase in the 90 days after a cutoff.
- **Features:** recency, frequency, monetary value, average discount, and average order value calculated through the cutoff only.
- **Validation:** latest eligible cutoff (2024-09-22) held out; earlier cutoffs train the models.
- **Models:** scaled logistic-regression baseline and `HistGradientBoostingClassifier` fallback.
- **Current result:** both models discriminate poorly on generated data (ROC-AUC about 0.51; PR-AUC about 0.11). The boosting model has lower Brier score (0.090) but selects nobody at 0.5. This is evidence **against** operational deployment, not a success claim.
- **Threshold:** 0.5 is reported only as a diagnostic. Production threshold selection must use intervention costs, capacity, incremental uplift, and calibration.
- **Fairness/stability:** no protected attributes exist. Acquisition-channel comparisons are stability checks, not a fairness audit.

## Retention optimization

Expected incremental value is `risk × future contribution proxy × uplift − cost`. Uplift and intervention costs are synthetic planning assumptions. Under documented assumptions no customers have positive expected value, so the correct output is an empty recommendation set. Validate uplift through a randomized treatment/control experiment before action.

## Scenario analysis

Base/upside/downside outputs are deterministic comparative statics. They are not forecasts and do not estimate causal price elasticity. Current contribution changes (+70.8k upside; -144.2k downside) are synthetic demonstrations and should only illustrate mechanics.

## Production gate

Do not deploy until real source data is available, definitions are signed off, temporal backtests cover multiple cycles, calibration and drift are monitored, treatment uplift is experimentally estimated, and privacy/fairness reviews are complete.

# Model card

> Status: portfolio demonstration. Current results use the deterministic synthetic demo and are not approved for operational decisions. Versioned machine-readable evidence is stored in `artifacts/*_metadata.json`.

## Demand forecast

- **Purpose:** monthly category demand planning.
- **Target/population:** units per month and category across five generated categories.
- **Training data:** 24 months, 2023-01-01 through 2024-12-31; synthetic demo when no UCI-compatible file is supplied.
- **Candidates:** seasonal naive, additive ETS, lag-feature histogram gradient boosting.
- **Features:** calendar position plus shifted lags/rolling history for the ML candidate; future values are excluded.
- **Validation:** expanding rolling-origin backtest over the last up to six months per category.
- **Recorded metrics:** seasonal naive MAE 54.63 and WAPE 11.11%; ETS MAE 61.67 and WAPE 12.54%; gradient boosting MAE 68.05 and WAPE 13.84%.
- **Selected behavior:** seasonal naive benchmark, because it has the lowest recorded WAPE.
- **Intended use:** illustrate benchmark comparison and API contracts; support demo scenario discussion.
- **Inappropriate use:** inventory commitments or external forecasts.
- **Monitoring:** WAPE/MAE by category and horizon, bias, missing periods, data drift, and benchmark champion/challenger comparison.

## Churn classifier

- **Purpose:** estimate behavioral inactivity risk, not treatment uplift.
- **Target:** no purchase during 90 days after a cutoff.
- **Population:** customers with transaction history available at each eligible cutoff.
- **Features:** recency, frequency, monetary value, average discount, average order value.
- **Training/validation:** earlier time cutoffs train; cutoff 2024-09-22 is held out.
- **Candidates:** scaled logistic regression baseline and histogram gradient boosting.
- **Recorded metrics:** logistic ROC-AUC 0.5127, PR-AUC 0.1064, Brier 0.2552; boosting ROC-AUC 0.5139, PR-AUC 0.1111, Brier 0.0898. At 0.5, boosting precision/recall/F1 are all zero.
- **Calibration/threshold:** Brier score is recorded; 0.5 is diagnostic only and is not economically selected.
- **Intended use:** demonstrate leakage-aware time splitting, transparent limitations, and typed scoring.
- **Inappropriate use:** customer targeting, adverse action, causal claims, or ROI claims.
- **Monitoring:** ROC-AUC, PR-AUC, Brier/calibration, score distribution, feature drift, segment stability, outcomes by cutoff, and business-value threshold tests.
- **Fairness:** protected attributes are unavailable. Acquisition-channel checks are stability checks, not a fairness assessment.

## Retention policy

This is a decision rule rather than a causal model. Expected value is `risk × future contribution proxy × assumed uplift - intervention cost`. Uplift and cost are synthetic assumptions. Recorded output selects zero customers, spends 0 of the 500 demo budget, and produces zero expected incremental value. A randomized holdout is required before estimating realized lift.

## Release gate

Do not operationalize until real representative data, signed KPI definitions, multiple temporal cycles, calibration, drift monitoring, privacy review, fairness review, experimentally estimated uplift, and production security/observability are in place.

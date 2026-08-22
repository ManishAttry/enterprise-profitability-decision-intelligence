# Enterprise Profitability, Planning & Decision Intelligence Platform

## Business problem

Management must decide where to allocate marketing and retention budget, which products/channels to protect or fix, and how to improve contribution margin without sacrificing retention or service. This portfolio project connects governed finance metrics, customer/product analytics, demand planning, churn validation, scenario sensitivity, and expected-value decisions in one reproducible workflow.

## Key business questions

- Where does revenue convert—or fail to convert—into contribution margin?
- Which customers, products, and channels create profitable growth?
- What demand should planners expect, and does complexity beat a transparent benchmark?
- Which retention actions have positive expected incremental contribution under budget constraints?

## Key results

Current recorded results use the deterministic **synthetic demo**, not a real company's performance:

- 24,000 transaction lines covering 2023-01-01 to 2024-12-31 passed recorded structural/business quality checks; prepared net revenue is 1,461,082.14.
- Seasonal naive is the forecast champion with rolling-origin WAPE **11.11%**, ahead of ETS (12.54%) and histogram gradient boosting (13.84%).
- Churn discrimination is near random (ROC-AUC about **0.51**), so the evidence supports **not deploying** churn targeting.
- The retention policy selects zero customers under recorded assumptions—a valid result when expected value is not positive.
- Scenario contribution is 454,023.43 base, 524,823.39 upside, and 309,822.15 downside. These are deterministic sensitivities, not forecasts.

See [decision summary](docs/decision_summary.md) and [final validation report](docs/validation_report.md).

## Architecture

```text
UCI-compatible source or seeded synthetic demo
                  -> Python preparation + quality manifest
                  -> PostgreSQL raw -> clean -> dw -> mart -> governance
                  -> Jupyter models + versioned artifacts
                  -> FastAPI + Postman
                  -> Excel management pack / Power BI Desktop kit
                  -> decision memo and executive narrative
```

Details: [architecture](docs/architecture.md) and [runbook](docs/runbook.md).

## Data

The preferred core is a locally supplied UCI Online Retail II-compatible file. If absent, the pipeline creates a clearly labeled 24-month `SYNTHETIC_DEMO`. Product cost, channel, returns, marketing, budget, inventory, and service fields are synthetic business assumptions. Raw and generated datasets are excluded from Git; provenance and assumptions are documented in `docs/data_provenance.md` and `docs/synthetic_data_assumptions.md`.

## SQL and governed finance

PostgreSQL separates `raw`, `clean`, `dw`, `mart`, `governance`, and `audit` schemas. Constraints, star-schema facts/dimensions, analytical marts, KPI views, and visible structural/business/freshness/reconciliation tests are in `sql/`. The management P&L is not a statutory statement or cash-flow statement.

## Analytics and ML

Nine notebooks cover profiling, EDA, customer and product/channel profitability, forecasting, churn, explainability, retention optimization, and scenarios. Forecasts use rolling-origin evaluation; churn uses a time-based holdout. Lightweight metadata and the model registry are versioned under `artifacts/`. Read the [model card](docs/model_card.md) before interpreting metrics.

## Optimization and recommendation

The retention rule distinguishes churn risk from incremental treatment effect:

`expected incremental contribution = risk × future contribution proxy × assumed uplift - intervention cost`

Because uplift is not observed experimentally, it remains an explicit scenario assumption. The recommendation is to improve measurement and run a randomized holdout—not to spend budget merely because a customer has a high score.

## Power BI and Excel

`tools/export_finance_bi.py` creates an Excel management pack and import-ready Power BI extracts. The Power BI kit contains explicit DAX, theme, relationships, reconciliation, RLS demonstration, and exactly four page blueprints. A `.pbix` is not fabricated; build and validate it in Power BI Desktop using `powerbi/README.md`.

## API and Postman

FastAPI exposes `GET /health`, `POST /score/churn`, `POST /forecast`, and `POST /scenario`, with typed validation and explicit warnings. Start it locally, open `http://127.0.0.1:8000/docs`, select **Business Decision Intelligence Local** in Postman, and run **Business Decision Intelligence API**.

## Validation and caveats

Validation is separated into technical, statistical, and business evidence. Recorded pipeline/finance checks pass, but PostgreSQL execution, completed Power BI reconciliation, and Docker results are reported only when actually run. No causal uplift, realized ROI, audited financial impact, actual cash flow, production readiness, or fairness audit is claimed. See [limitations](docs/limitations.md).

## Quick starts

### Local Python

```bat
python -m venv .venv
.venv\Scripts\activate
python -m pip install -r requirements.txt
python -m pip install -e .
python -m bdi_pipeline.pipeline
python -m pytest
```

### Jupyter

```bat
python tools\build_analytics_notebooks.py
python tools\execute_notebooks.py
```

### PostgreSQL

```bat
set BDI_PG_DSN=postgresql://bdi_app:YOUR_LOCAL_PASSWORD@localhost:5432/bdi
python -m bdi_pipeline.warehouse_loader
```

Use only a disposable/local project database: the demo loader rebuilds analytical schemas.

### API and Postman

```bat
uvicorn bdi_api.app:app --host 127.0.0.1 --port 8000
```

Then run the saved Postman collection with the local environment.

### Docker (optional packaging)

```bat
copy .env.example .env
REM Change POSTGRES_PASSWORD in .env before shared use
docker compose config
docker compose up --build
```

Docker packages FastAPI and PostgreSQL; it does **not** replace the local project, Jupyter, Excel, Postman, or Power BI Desktop workflows.

### Excel and Power BI

```bat
python tools\export_finance_bi.py
```

Open the generated workbook; follow `powerbi/README.md` for Desktop import, measures, RLS demo, and reconciliation.

## Project structure

```text
artifacts/           versioned model metadata; generated outputs handled selectively
config/              deterministic pipeline configuration
data/                optional raw and generated prepared data (Git-ignored)
docs/                architecture, models, validation, decisions, portfolio material
notebooks/           exploratory analytics and model development
postman/             collection and local environment
powerbi/             Desktop build kit, DAX, theme, reconciliation
sql/                 layered warehouse, marts, governed KPIs, tests
src/bdi_pipeline/    reusable preparation and warehouse-loading code
src/bdi_api/         typed FastAPI application
Dockerfile           non-root API runtime
docker-compose.yml   FastAPI + PostgreSQL packaging and health checks
```

## Portfolio material

- [Executive deck source](docs/executive_deck.md)
- [Decision memo](docs/decision_memo.md)
- [Interview walkthrough](docs/interview_walkthrough.md)
- [GitHub and CV guidance](docs/github_cv_guidance.md)

Markdown sources are supplied instead of invented PDFs because conversion tooling has not been established.

## Future improvements

Onboard governed real data; add schema migrations, authentication, TLS, secret management and observability; collect longer histories; estimate retention uplift experimentally; monitor calibration/drift; complete Power BI Desktop reconciliation; and run the separately planned exhaustive final validation pass.

# Architecture

## Purpose

The platform connects transaction history to governed finance metrics, planning models, and management decisions. Docker packages the API and PostgreSQL runtime; it does not replace the Windows, Jupyter, PostgreSQL, Excel, Power BI, or Postman workflows.

## Logical flow

```text
UCI-compatible local file OR deterministic synthetic demo
                         |
                  Python pipeline
                         |
          prepared CSVs + quality manifest
                /                    \
       PostgreSQL warehouse       Jupyter analysis
 raw -> clean -> dw -> mart       models + metadata
          -> governance                 |
                \                       /
                 FastAPI + Postman
                         |
              Excel / Power BI kit
                         |
           recommendation and memo
```

## Components

- **Pipeline (`src/bdi_pipeline`)**: validates an optional UCI-compatible source or creates a seeded demo core; adds explicitly synthetic costs, channels, returns, budgets, inventory, marketing, and service data.
- **PostgreSQL (`sql/`)**: separates ingestion (`raw`), typed records (`clean`), conformed star schema (`dw`), analysis outputs (`mart`), governed KPI views (`governance`), and run/test evidence (`audit`).
- **Notebooks**: exploratory and model-development work remains in `.ipynb`; reusable orchestration and serving code is in `.py`.
- **Artifacts**: lightweight model binaries and JSON metadata support reproducibility. Generated CSV and finance outputs are not required in Git.
- **FastAPI (`src/bdi_api`)**: exposes health, churn scoring, seasonal-naive forecast, and deterministic scenarios with typed contracts and explicit warnings.
- **Consumers**: Postman validates API behavior; Excel and Power BI consume governed-equivalent outputs.

## Deployment view

`docker-compose.yml` starts PostgreSQL, waits for database health, then starts the API container. The API entrypoint generates deterministic prepared data, rebuilds the warehouse, and launches Uvicorn as a non-root user. Named volumes persist PostgreSQL state. Environment variables configure ports and local credentials; a real deployment must inject a strong password from its secret manager and terminate TLS at a trusted proxy.

## Key design decisions

1. **Star schema** keeps business measures at an explicit grain and makes SQL/Power BI behavior explainable.
2. **Governed KPI views** prevent separate formulas in notebooks, SQL, Excel, and dashboards.
3. **Seeded synthetic layer** fills unavailable finance fields without presenting them as real observations.
4. **Benchmark-first modeling** retains seasonal naive because it beat more complex candidates in the recorded backtest.
5. **Artifact-backed API** demonstrates serving while refusing to imply that weak demo models are production ready.
6. **Simple Compose packaging** is sufficient for a portfolio deployment; orchestration platforms would add complexity without current need.

## Operational boundaries

The Compose startup rebuild is intentionally destructive to analytical schemas because `sql/00_init.sql` drops and recreates them. It is appropriate for a reproducible demo, not a shared production database. Production evolution requires migrations, backups, least-privilege database roles, observability, concurrency sizing, and separate model/data release pipelines.

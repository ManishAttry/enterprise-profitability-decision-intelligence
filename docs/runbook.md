# Reproducibility runbook

## Prerequisites

- Python 3.10+ and Git; PostgreSQL 16 for the database path.
- Jupyter for notebook work, Postman for API validation, Excel and Power BI Desktop for desktop deliverables.
- Docker Desktop is optional and packages FastAPI plus PostgreSQL; it does not replace the local workflow.

## Setup (Windows, from repository root)

```bat
python -m venv .venv
.venv\Scripts\activate
python -m pip install -r requirements.txt
python -m pip install -e .
```

## Optional UCI source

Place an Online Retail II workbook/CSV under `data/raw/` and set `BDI_RAW_RETAIL_PATH` in a local `.env`-loading workflow or edit `config/pipeline.json`. Raw files are not committed.

## Run

```bat
python -m bdi_pipeline.pipeline
```

For a quick smoke run:

```bat
python -m bdi_pipeline.pipeline --rows 500 --output-dir data/smoke
```

## Load PostgreSQL and execute SQL controls

Create the `bdi` database/user (or use your existing local database), set `BDI_PG_DSN`, then run:

```bat
set BDI_PG_DSN=postgresql://bdi_app:YOUR_LOCAL_PASSWORD@localhost:5432/bdi
python -m bdi_pipeline.warehouse_loader
```

The loader executes `sql/00_init.sql` through `sql/05_tests.sql`. **It drops and rebuilds analytical schemas**, so point it only at a disposable/local project database.

## Execute notebooks and model artifacts

```bat
python tools\build_analytics_notebooks.py
python tools\execute_notebooks.py
```

## Build Excel and Power BI inputs

```bat
python tools\export_finance_bi.py
```

Open `artifacts/finance_bi/Enterprise_Management_Finance_Pack.xlsx`. For Power BI Desktop, follow `powerbi/README.md`, import the generated extracts, create the documented relationships/measures, and complete `powerbi/reconciliation.md` before publishing.

## Launch and validate the API

```bat
uvicorn bdi_api.app:app --host 127.0.0.1 --port 8000
```

Open `http://127.0.0.1:8000/docs`, then select **Business Decision Intelligence Local** in Postman and run the collection.

## Docker packaging (optional)

Copy `.env.example` to `.env`, choose a local password, then:

```bat
docker compose config
docker compose up --build
```

Compose waits for PostgreSQL health; the API container creates deterministic demo data, rebuilds the disposable warehouse, and starts on `http://localhost:8000`. Inspect with `docker compose ps` and `docker compose logs api`. Stop with `docker compose down`; add `-v` only when you also intend to delete the database volume.

## Validate

```bat
python -m pytest
```

Generated CSVs, `manifest.json`, and `data_quality_summary.json` are written to the configured output directory. A non-zero pipeline exit indicates failed quality checks. See `docs/validation_report.md` for recorded evidence and outstanding manual controls.

# Final validation report

## Scope and evidence boundary

This report records the final repository validation pass performed from fresh Python processes. The current run uses the deterministic **SYNTHETIC_DEMO** because no local UCI source was supplied. Synthetic results demonstrate mechanics only: they are not audited company performance, causal effects, realized ROI, production forecasts, cash flow, or deployment approval.

PostgreSQL, Docker, Power BI Desktop, and PDF conversion were unavailable in this environment and are therefore listed as residual manual controls rather than claimed as executed. Git was installed, but this folder was not a Git repository, so history and tracked-file checks were not possible.

## Repairs made

- Removed the changing wall-clock timestamp from `manifest.json`; complete pipeline outputs are now byte-for-byte deterministic for identical configuration and input.
- Added an automated regression test covering complete pipeline output determinism.
- Re-ran affected checks after repair.

## Technical validation

| Area | Exact final evidence | Result |
|---|---|---|
| Dependencies/imports | `requirements.txt` and `pyproject.toml` cover runtime, test, notebook, API, PostgreSQL, Excel, and HTTP-test imports. `compileall` completed; imports of pipeline, loader, and API printed `IMPORT_SMOKE_OK`. | Pass |
| Deterministic pipeline | Two fresh executions produced identical hashes for every file under `data/processed`; `PIPELINE_DETERMINISTIC True`. | Pass after repair |
| Data quality | 24,000 transaction lines, 2023-01-01 08:00:00 through 2024-12-31 20:00:00; all 10 structural/business checks passed; net revenue 1,461,082.14; returned units 2,586. | Pass; synthetic demo |
| Python tests | `python -m pytest`: **13 passed in 10.03s**. | Pass; 314 third-party deprecation warnings remain |
| Notebooks | `python tools\execute_notebooks.py` executed all nine notebooks in separate clean kernels with `allow_errors=False`; all nine printed `PASS`. | Pass; benign local ZMQ/TCP warnings observed |
| Metadata/artifacts | Ten JSON files across processed data, model metadata, finance validation, and Power BI theme parsed successfully. Registry records dataset version, periods, features, metrics, assumptions, and model versions. | Pass |
| FastAPI/OpenAPI | OpenAPI returned exactly `/health`, `/score/churn`, `/forecast`, `/scenario`. Valid endpoint tests passed; missing/empty/out-of-range/unknown inputs returned expected 404/422 behavior. | Pass |
| Postman v3 files | 11 Postman YAML files parsed; collection definition, four requests, examples, environment variable, methods, paths, bodies, and example-resource paths are coherent with OpenAPI. | Pass static validation; live collection run not claimed |
| Excel/Power BI exporter | Fresh exporter run reported exact sheets, formulas, tables, charts, freeze panes, and extracts all `true`; generated workbook and reconciliation extracts exist. | Pass automated exporter checks |
| SQL | Scripts are ordered `00`–`05`; static schema/reference scan passed. DDL includes PK/FK/NOT NULL/UNIQUE/CHECK constraints; marts cover governed economics, P&L, profitability, variance, PVM, cohorts, Pareto, anomalies, and controls. | Pass static review only |
| Docker/Compose | Dockerfile uses a slim pinned major runtime, non-root user, health check, and explicit command. Compose defines PostgreSQL/API health dependency, volume, environment substitution, and ports. | Pass static review only |
| Documentation | Local Markdown-link scan passed. Windows commands in README/runbook use `python -m`, `.venv\Scripts\activate`, `set`, and backslash paths. File and limitation claims were cross-checked. | Pass |
| Secrets | Targeted scan found 0 private keys, AWS keys, GitHub tokens, or assigned generic secrets. `.env` and key formats are ignored; `.env.example` is explicitly allowed. | Pass targeted scan only |
| Empty/stale files | Only intentional `.gitkeep` placeholders were empty. Generated caches/build metadata are ignored. | Pass |
| Portfolio completeness | Architecture, provenance, dictionaries, assumptions, controls, model card, limitations, runbook, five-slide source, decision memo, demo/interview walkthrough, CV guidance, Excel pack, four-page Power BI kit, API, SQL, and Docker packaging are present. | Pass with manual deliverables below |

## Statistical validation

- Forecasting uses rolling-origin validation. Recorded WAPE: seasonal naive **11.11%**, ETS **12.54%**, histogram gradient boosting **13.84%**. The transparent benchmark remains champion; synthetic seasonality and only 24 months of history limit inference.
- Churn uses a time-based cutoff and a 90-day inactivity label. Logistic and boosting ROC-AUC are about **0.51**, so discrimination is near random. Boosting Brier score is **0.0898**, but its 0.5 threshold identifies no positives. The model must not be deployed for targeting.
- No protected attributes exist, so no demographic fairness conclusion is possible. Segment stability is a business-segment check, not a fairness audit.
- Scenario intervals and optimization sensitivities are assumption ranges, not confidence intervals from causal evidence.

## Business validation

- The governed management P&L is not statutory accounting and does not claim actual cash flow.
- Retention optimization distinguishes churn risk from incremental treatment effect. Under recorded assumptions it selects zero customers, spends zero of the 500 demo budget, and returns zero expected incremental value; this is preferable to funding negative-value actions.
- Scenario contribution is 454,023.43 base, 524,823.39 upside (+70,799.97), and 309,822.15 downside (-144,201.27). These are deterministic sensitivities, not forecasts or causal impacts.
- Defensible recommendation: retain seasonal naive as benchmark, do not deploy churn targeting, replace synthetic inputs with governed data, and estimate intervention uplift using a randomized holdout before budget allocation.

## Residual manual validation checklist

1. **PostgreSQL:** provision a disposable PostgreSQL 16 database; run `python -m bdi_pipeline.warehouse_loader`; confirm `sql/05_tests.sql` leaves every `audit.test_result.failures` at zero. PostgreSQL was not available here.
2. **SQL-to-BI reconciliation:** after the database run, reconcile revenue, refunds, COGS, marketing, and contribution to Excel/Power BI within £0.01 and sign the control checklist.
3. **Power BI Desktop:** build/refresh exactly four core pages, validate relationships and explicit DAX, test drill-through/tooltips/slicers/formatting, and test both RLS demo identities. No `.pbix`, screenshots, or Desktop execution is claimed.
4. **Docker:** where Docker is installed, run `docker compose config`, build, start, inspect health/logs, call all four endpoints, and stop the stack. No Docker execution is claimed.
5. **Postman live run:** start FastAPI, select **Business Decision Intelligence Local**, run all four saved requests, and retain the run result. Static YAML/coherence checks passed here.
6. **Git/secrets:** initialize or open the intended Git repository, inspect `git status` and tracked files, run a dedicated history-aware secret scanner, and create meaningful commits. This folder had no `.git` directory.
7. **Power BI/PDF portfolio files:** export approved dashboard screenshots/PDF and convert the supplied Markdown deck/memo only with established desktop tooling; no fabricated binary or PDF is included.
8. **Real-data gate:** obtain and document the actual UCI file/download date and rerun every control. Do not generalize current synthetic metrics to a real business.

## Final status

All automated checks available in this environment pass after the determinism repair. Remaining items require unavailable external runtimes or human desktop review and are explicitly unvalidated above.

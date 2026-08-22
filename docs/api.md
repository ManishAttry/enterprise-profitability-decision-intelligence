# Business Decision Intelligence API

## Purpose and limitations

This FastAPI stage exposes reproducible notebook artifacts as a small typed API. It is a portfolio demonstration, not an operational decision engine. The current prepared core is labeled `SYNTHETIC_DEMO`; the churn model has near-random validation discrimination, the forecast uses a seasonal-naive benchmark on 24 months of generated history, and scenarios are deterministic comparative statics rather than forecasts or causal estimates.

## Run locally

```bat
python -m pip install -r requirements.txt
uvicorn bdi_api.app:app --host 127.0.0.1 --port 8000
```

Interactive OpenAPI documentation is at `http://127.0.0.1:8000/docs`; the schema is at `/openapi.json`.

## Endpoints

- `GET /health` checks required prepared files and artifacts.
- `POST /score/churn` accepts `{"customer_id":"C000001"}`. Features are derived from prepared customer transactions as of the latest transaction date, then passed to the saved classifier. Unknown customers return 404.
- `POST /forecast` accepts `{"horizon_months":3,"category":"Home"}`. Category is optional. It repeats observed category demand from the same month one year earlier and reports saved rolling-origin benchmark metadata.
- `POST /scenario` accepts one of `Base`, `Upside`, or `Downside`. It returns the saved assumptions and deterministic notebook result.

FastAPI returns 422 for malformed or out-of-range payloads and 503 when required local artifacts are unavailable.

## Validation

Run `python -m pytest`. The API tests cover health, valid/unknown/malformed churn, reproducible and invalid forecasts, and valid/invalid scenarios. The local Postman collection mirrors these contracts and adds response schema and business-sanity checks.

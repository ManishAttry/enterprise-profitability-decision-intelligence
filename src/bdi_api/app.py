"""FastAPI entry point for analytics demonstrations."""

from fastapi import FastAPI, HTTPException

from .schemas import (
    ChurnRequest, ChurnResponse, ForecastRequest, ForecastResponse, HealthResponse,
    ScenarioRequest, ScenarioResponse,
)
from .services import ResourceUnavailable, forecast, readiness, scenario, score_churn

app = FastAPI(
    title="Business Decision Intelligence API",
    version="0.1.0",
    description=(
        "Artifact-backed demonstration API. Current inputs and economics may be synthetic; "
        "forecast, churn, and scenario outputs are decision-support demonstrations, not audited predictions."
    ),
)


@app.get("/health", response_model=HealthResponse, tags=["Operations"])
def health() -> HealthResponse:
    data_ready, artifacts_ready = readiness()
    return HealthResponse(
        status="ok" if data_ready and artifacts_ready else "degraded",
        service="business-decision-intelligence-api",
        version=app.version,
        data_ready=data_ready,
        artifacts_ready=artifacts_ready,
    )


@app.post("/score/churn", response_model=ChurnResponse, tags=["Customer"])
def churn_score(request: ChurnRequest) -> ChurnResponse:
    try:
        return ChurnResponse(**score_churn(request.customer_id))
    except KeyError:
        raise HTTPException(status_code=404, detail=f"Customer '{request.customer_id}' was not found in prepared data")
    except ResourceUnavailable as exc:
        raise HTTPException(status_code=503, detail=str(exc))


@app.post("/forecast", response_model=ForecastResponse, tags=["Planning"])
def demand_forecast(request: ForecastRequest) -> ForecastResponse:
    try:
        return ForecastResponse(**forecast(request.horizon_months, request.category))
    except KeyError:
        raise HTTPException(status_code=404, detail=f"Category '{request.category}' was not found in prepared data")
    except ResourceUnavailable as exc:
        raise HTTPException(status_code=503, detail=str(exc))


@app.post("/scenario", response_model=ScenarioResponse, tags=["Planning"])
def scenario_analysis(request: ScenarioRequest) -> ScenarioResponse:
    try:
        return ScenarioResponse(**scenario(request.scenario.value))
    except ResourceUnavailable as exc:
        raise HTTPException(status_code=503, detail=str(exc))

"""Typed public API contracts."""

from enum import Enum

from pydantic import BaseModel, Field


class HealthResponse(BaseModel):
    status: str
    service: str
    version: str
    data_ready: bool
    artifacts_ready: bool


class ChurnRequest(BaseModel):
    customer_id: str = Field(min_length=1, max_length=64, examples=["C000001"])


class ChurnFeatures(BaseModel):
    recency: int = Field(ge=0)
    frequency: int = Field(ge=1)
    monetary: float
    avg_discount: float = Field(ge=0, le=1)
    aov: float


class ChurnResponse(BaseModel):
    customer_id: str
    churn_probability: float = Field(ge=0, le=1)
    risk_band: str
    as_of_date: str
    features: ChurnFeatures
    model_label: str
    source_type: str
    limitations: list[str]


class ForecastRequest(BaseModel):
    horizon_months: int = Field(default=3, ge=1, le=12)
    category: str | None = Field(default=None, min_length=1, max_length=100)


class ForecastPoint(BaseModel):
    month: str
    category: str
    forecast_units: float = Field(ge=0)


class ForecastResponse(BaseModel):
    method: str
    horizon_months: int
    forecasts: list[ForecastPoint]
    validation: str
    benchmark_wape: float | None = Field(default=None, ge=0)
    warning: str


class ScenarioName(str, Enum):
    base = "Base"
    upside = "Upside"
    downside = "Downside"


class ScenarioRequest(BaseModel):
    scenario: ScenarioName


class ScenarioAssumptions(BaseModel):
    price: float
    volume: float
    unit_cost: float
    marketing: float
    return_pressure: float


class ScenarioResponse(BaseModel):
    scenario: ScenarioName
    assumptions: ScenarioAssumptions
    revenue: float
    contribution: float
    contribution_margin_pct: float
    contribution_change_vs_base: float
    warning: str

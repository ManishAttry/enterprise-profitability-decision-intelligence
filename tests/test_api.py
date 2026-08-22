from fastapi.testclient import TestClient

from bdi_api.app import app

client = TestClient(app)


def test_health():
    response = client.get("/health")
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ok"
    assert body["data_ready"] and body["artifacts_ready"]


def test_valid_churn_derives_customer_features():
    response = client.post("/score/churn", json={"customer_id": "C000001"})
    assert response.status_code == 200
    body = response.json()
    assert 0 <= body["churn_probability"] <= 1
    assert body["features"]["frequency"] >= 1
    assert body["source_type"] == "SYNTHETIC_DEMO"
    assert body["limitations"]


def test_unknown_churn_customer_is_useful_404():
    response = client.post("/score/churn", json={"customer_id": "DOES-NOT-EXIST"})
    assert response.status_code == 404
    assert "not found" in response.json()["detail"]


def test_invalid_churn_payload_is_422():
    response = client.post("/score/churn", json={"customer_id": ""})
    assert response.status_code == 422


def test_forecast_is_seasonal_naive_and_reproducible():
    payload = {"horizon_months": 2, "category": "Home"}
    left = client.post("/forecast", json=payload)
    right = client.post("/forecast", json=payload)
    assert left.status_code == 200
    assert left.json() == right.json()
    assert len(left.json()["forecasts"]) == 2
    assert left.json()["benchmark_wape"] == 0.111096


def test_invalid_forecast_horizon_and_category():
    assert client.post("/forecast", json={"horizon_months": 0}).status_code == 422
    assert client.post("/forecast", json={"category": "unknown"}).status_code == 404


def test_scenario_uses_saved_assumptions():
    response = client.post("/scenario", json={"scenario": "Upside"})
    assert response.status_code == 200
    body = response.json()
    assert body["assumptions"]["volume"] == 1.06
    assert body["contribution_change_vs_base"] > 0
    assert "not a forecast" in body["warning"]


def test_invalid_scenario_is_422():
    assert client.post("/scenario", json={"scenario": "Optimistic"}).status_code == 422

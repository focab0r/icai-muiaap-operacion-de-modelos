"""S9.4 — Tests que escribe el alumnado.

Cada test empieza en rojo con `pytest.fail`. Sustituye esa línea por el test
real; la entrega se considera completa cuando toda la suite está en verde.
"""

import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from wine_api.dependencies import get_predictor  # noqa: F401 - pista S9.4a
from wine_api.export_openapi import render_openapi
from wine_api.predictor import UnavailablePredictor  # noqa: F401 - pista S9.4a


def test_prediction_returns_503_when_model_is_unavailable(
    client: TestClient, valid_payload: dict
) -> None:
    # S9.4a: sin tocar el código de la API, haz que `get_predictor`
    # devuelva un UnavailablePredictor con `app.dependency_overrides` (llega
    # desde `client.app`). Comprueba status 503 y `error.code`. Limpia el
    # override al terminar para no contaminar otros tests.
    app = client.app
    app.dependency_overrides[get_predictor] = UnavailablePredictor
    try:
        response = client.post("/v1/predictions", json=valid_payload)
    finally:
        app.dependency_overrides.clear()

    assert response.status_code == 503
    body = response.json()
    assert body["error"]["code"] == "model_unavailable"

@pytest.mark.parametrize(
    ("field", "value"),
    [
        pytest.param("alcohol", 4.99, id="alcohol-below-min"),
        pytest.param("alcohol", 20.01, id="alcohol-above-max"),
        pytest.param("chlorides", -0.01, id="chlorides-negative"),
        pytest.param("sulphates", None, id="sulphates-null"),
        pytest.param("residual_sugar", "mucho", id="residual_sugar-text"),
        pytest.param("citric_acid", True, id="citric_acid-bool"),
    ],
)
def test_out_of_contract_values_are_rejected(
    client: TestClient, valid_payload: dict, field: str, value: object
) -> None:
    valid_payload["features"][field] = value

    response = client.post("/v1/predictions", json=valid_payload)

    assert response.status_code == 422
    body = response.json()
    assert body["error"]["code"] == "validation_error"
    assert [f["field"] for f in body["error"]["fields"]] == [f"features.{field}"]
    # S9.4b: convierte este test en `@pytest.mark.parametrize` con al
    # menos cinco casos (justo por debajo y por encima de un rango, None, un
    # texto...). Para cada uno comprueba 422 y que `fields` señala exactamente
    # `features.<campo>`.


def test_range_limits_are_inclusive(client: TestClient, valid_payload: dict) -> None:
    # S9.4c: los límites del contrato son inclusivos. Demuéstralo con los
    # dos extremos de `alcohol` (5 y 20): ambos deben devolver 200.
    for alcohol in (5, 20):
        valid_payload["features"]["alcohol"] = alcohol

        response = client.post("/v1/predictions", json=valid_payload)

        assert response.status_code == 200, (alcohol, response.json())
        assert response.json()["prediction"]["quality_band"] in {
            "needs_review",
            "acceptable",
            "excellent",
        }

CONTRACT_PATH = Path(__file__).resolve().parents[1] / "contracts" / "openapi.json"

def test_openapi_matches_versioned_contract() -> None:
    # S9.4d: genera `contracts/openapi.json` con
    # `uv run python -m wine_api.export_openapi` y versiónalo en Git. Después
    # compara el JSON de `render_openapi()` con el archivo: si alguien cambia el
    # contrato sin querer, este test lo detecta en la revisión.
    assert CONTRACT_PATH.exists(), (
        f"{CONTRACT_PATH} not found: run `uv run python -m wine_api.export_openapi`"
    )

    expected = json.loads(CONTRACT_PATH.read_text(encoding="utf-8"))
    current = json.loads(render_openapi())

    assert current == expected, (
        "The OpenAPI contract changed. If the change is intended, regenerate it "
        "with `uv run python -m wine_api.export_openapi` and commit the file."
    )

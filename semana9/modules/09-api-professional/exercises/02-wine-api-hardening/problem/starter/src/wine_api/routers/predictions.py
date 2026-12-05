from dataclasses import asdict
from datetime import datetime, timezone

from typing import Annotated

from fastapi import APIRouter, Body

from wine_api.dependencies import PredictorDep, RequestIdDep
from wine_api.schemas import PredictionRequest, PredictionResponse, ErrorResponse, Prediction
from wine_api.schemas import (
    VALID_FEATURES_EXAMPLE,
    ErrorResponse,
    Prediction,
    PredictionRequest,
    PredictionResponse,
)

# S9.3a: mueve aquí `prefix="/v1/predictions"` y `tags=["predictions"]`.
# S9.3c: declara a nivel de router `responses=` para 400, 422 y 503 con
# `{"model": ErrorResponse, "description": ...}`. Así el 422 deja de
# documentarse como `HTTPValidationError`, que ya no es lo que devolvemos.
router = APIRouter()

PREDICTION_EXAMPLES = {
    "valid": {
        "summary": "Valid red wine",
        "description": "All eleven features inside their ranges. Returns **200**.",
        "value": {"features": VALID_FEATURES_EXAMPLE},
    },
    "out_of_range": {
        "summary": "Alcohol above the maximum",
        "description": (
            "`alcohol` = 25 exceeds the limit of 20. Returns **422** with "
            '`fields[0].field == "features.alcohol"`.'
        ),
        "value": {"features": {**VALID_FEATURES_EXAMPLE, "alcohol": 25.0}},
    },
    "wrong_type": {
        "summary": "Text instead of a number",
        "description": (
            "`density` must be a number; strings and booleans are rejected. "
            "Returns **422** pointing at `features.density`."
        ),
        "value": {"features": {**VALID_FEATURES_EXAMPLE, "density": "high"}},
    },
    "missing_field": {
        "summary": "Missing feature",
        "description": "`ph` is required. Returns **422** pointing at `features.ph`.",
        "value": {
            "features": {k: v for k, v in VALID_FEATURES_EXAMPLE.items() if k != "ph"}
        },
    },
}

@router.post("/v1/predictions",
    tags=["predictions"],
    summary="Predict wine quality",
    responses={503: {"model": ErrorResponse, "description": "Common 500 error to indicate there is a problem in the server"},
        400: {"model": ErrorResponse, "description": "Bad request from the client"},
        422: {"model": ErrorResponse, "description": "Unable to process the request because the request is malformed"}},
    response_description=(
        "Public prediction (quality band, confidence and versions), plus the "
        "`request_id` and the UTC time it was served."
    ),
    description="Predict the quality band of a red wine from its physicochemical features"
    )
def create_prediction(
    payload: Annotated[PredictionRequest, Body(openapi_examples=PREDICTION_EXAMPLES)],
    predictor: PredictorDep,
    request_id: RequestIdDep,
) -> PredictionResponse:
    # S9.3e: añade summary, response_description y un docstring útil para
    # quien consume la API (campos, rangos, decimales de confidence).
    # S9.3f: ofrece en Swagger al menos tres ejemplos de cuerpo (uno válido
    # y dos inválidos). Investiga `Annotated[PredictionRequest, Body(...)]` con
    # `openapi_examples=`; usa VALID_FEATURES_EXAMPLE como base.
    output = predictor.predict(payload.features)
    p = Prediction.model_validate(output, from_attributes=True)
    pr = PredictionResponse(prediction=p, request_id=request_id, served_at=datetime.now(timezone.utc))
    # S9.1e: este dict expone `raw_score` y la confianza sin redondear.
    # Declara `-> PredictionResponse` y construye el modelo; para pasar de la
    # dataclass ModelOutput a Prediction investiga `from_attributes=True`.
    return pr
    #return {"prediction": asdict(output), "request_id": request_id}

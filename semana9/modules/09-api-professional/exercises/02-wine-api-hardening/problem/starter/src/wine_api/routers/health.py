from fastapi import APIRouter

from wine_api.dependencies import PredictorDep, RequestIdDep
from wine_api.errors import ModelUnavailableError
from wine_api.schemas import ErrorResponse, HealthResponse  # noqa: F401 - pista para S9.1d

SERVICE_NAME = "wine-quality-prediction"

# S9.3a: declara `tags=["health"]` en el router, no en include_router().
router = APIRouter()


# S9.3b: añade `summary=`, `response_description=` y un docstring que diga
# cuándo usar el endpoint y qué significa un 503. Documenta el 503 con
# `responses={503: {"model": ErrorResponse, "description": ...}}`.
@router.get("/health",
    tags=["health"],
    summary="Check the health of the server",
    response_description="Successful Response",
    responses={
        503: {
            "model": ErrorResponse,
            "description": "Common error to indicate there is a problem in the server"
            }
        },
    description="Check if the system is up and working fine"
    )
def read_health(predictor: PredictorDep, request_id: RequestIdDep):
    # S9.2f: sustituye el HTTPException por `ModelUnavailableError`: el
    # dominio no debería saber de HTTP y el manejador produce el sobre común.
    if not predictor.is_ready():
        raise ModelUnavailableError()
    # S9.1d: declara `-> HealthResponse` y devuelve una instancia.
    h = HealthResponse(
        status="ok",
        service=SERVICE_NAME,
        model_status="ready",
        model_version=predictor.model_version,
        request_id=request_id)
    return h

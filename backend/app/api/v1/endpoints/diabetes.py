from fastapi import APIRouter, Depends, HTTPException, status

from app.core.config import Settings, settings_from_request
from app.schemas.diabetes import DiabetesInput, DiabetesPrediction
from app.services.diabetes_model import ModelUnavailableError, predict_diabetes


router = APIRouter(
    prefix="/diabetes",
    tags=["diabetes"],
)


@router.post(
    "/predict",
    response_model=DiabetesPrediction,
    responses={503: {"description": "The diabetes model is not available on this server."}},
)
def predict(
    data: DiabetesInput,
    settings: Settings = Depends(settings_from_request),
) -> DiabetesPrediction:
    try:
        result = predict_diabetes(data.model_dump(), settings.diabetes_model_path)
    except ModelUnavailableError:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="The diabetes research model is not available on this server.",
        ) from None
    return DiabetesPrediction(**result)

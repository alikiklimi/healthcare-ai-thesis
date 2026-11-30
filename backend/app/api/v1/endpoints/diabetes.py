from fastapi import APIRouter

from app.schemas.diabetes import DiabetesInput
from app.services.diabetes_model import predict_diabetes


router = APIRouter(
    prefix="/diabetes",
    tags=["diabetes"],
)


@router.post("/predict")
def predict(data: DiabetesInput):
    return predict_diabetes(data.model_dump())
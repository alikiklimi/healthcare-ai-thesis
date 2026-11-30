from pydantic import BaseModel, Field


class DiabetesInput(BaseModel):
    Pregnancies: int = Field(ge=0, le=20)
    Glucose: float = Field(ge=0, le=300)
    BloodPressure: float = Field(ge=0, le=200)
    SkinThickness: float = Field(ge=0, le=100)
    Insulin: float = Field(ge=0, le=1000)
    BMI: float = Field(ge=0, le=80)
    DiabetesPedigreeFunction: float = Field(ge=0, le=3)
    Age: int = Field(ge=21, le=120)


class DiabetesPrediction(BaseModel):
    """Model output. The score is an uncalibrated model score, not a clinical risk."""

    predicted_class: int
    positive_class_score: float = Field(ge=0, le=1)
    model_name: str
    model_version: str
    disclaimer: str
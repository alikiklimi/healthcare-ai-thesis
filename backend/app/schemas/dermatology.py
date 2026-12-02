from typing import Literal

from pydantic import BaseModel, Field

ImageMediaType = Literal["image/jpeg", "image/png"]


class ImageSummary(BaseModel):
    """What the server learned about the upload. No pixel data, EXIF or file name is returned."""

    media_type: ImageMediaType
    width: int = Field(gt=0)
    height: int = Field(gt=0)


class DermatologyModelInfo(BaseModel):
    name: str
    version: str
    is_placeholder: bool


class ClassScore(BaseModel):
    """One HAM10000 class code and an uncalibrated model score (not a probability of disease)."""

    label: str
    score: float = Field(ge=0, le=1)


class DermatologyAnalysis(BaseModel):
    image: ImageSummary
    model: DermatologyModelInfo
    # Both stay empty while only the placeholder is connected: no score is ever invented.
    predicted_class: str | None
    class_scores: list[ClassScore]
    labels: list[str]
    message: str
    image_retained: Literal[False] = False
    disclaimer: str

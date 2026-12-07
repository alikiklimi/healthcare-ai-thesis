"""Application settings, loaded from environment variables and an optional `.env` file."""
from functools import lru_cache
from pathlib import Path
from typing import Annotated, Literal

from fastapi import Request
from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, NoDecode, SettingsConfigDict

from app.services.dermatology_onnx import MODEL_SHA256

# backend/models/diabetes_model.joblib — the location the PoC service always used.
DEFAULT_DIABETES_MODEL_PATH = Path(__file__).resolve().parents[2] / "models" / "diabetes_model.joblib"
# backend/models/pima_d5_logreg.json — D5 Pima logistic regression as plain JSON parameters (WP4).
DEFAULT_DIABETES_D5_PARAMS_PATH = Path(__file__).resolve().parents[2] / "models" / "pima_d5_logreg.json"
# backend/models/dermatology_resnet18.onnx — ONNX export of the WP7 research model (git-ignored).
DEFAULT_DERMATOLOGY_MODEL_PATH = Path(__file__).resolve().parents[2] / "models" / "dermatology_resnet18.onnx"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        env_prefix="ALIK_",
        extra="ignore",
    )

    app_name: str = "Αλικάντζαρος API"
    app_version: str = "0.1.0"
    environment: Literal["development", "test", "production"] = "development"
    api_v1_prefix: str = "/api/v1"
    # Comma-separated in the environment, e.g. "http://localhost:5173,http://127.0.0.1:5173"
    cors_origins: Annotated[list[str], NoDecode] = ["http://localhost:5173"]
    # Trusted, locally trained Experiment 0 artifact (never committed to Git).
    # Relative paths resolve against the server's working directory.
    diabetes_model_path: Path = DEFAULT_DIABETES_MODEL_PATH
    # D5 model parameters exported by machine-learning/diabetes (export_app params); JSON, never pickle.
    # Fitted parameters count as weights: git-ignored, never committed.
    diabetes_d5_params_path: Path = DEFAULT_DIABETES_D5_PARAMS_PATH
    # Upper bound for one dermatology image upload, in bytes (held in memory only, never stored).
    dermatology_max_upload_bytes: int = Field(default=5 * 1024 * 1024, gt=0, le=20 * 1024 * 1024)
    # ONNX research model (never committed). Absent file → the placeholder response; a file whose
    # SHA-256 differs from the pinned hash is refused (503), never used.
    dermatology_model_path: Path = DEFAULT_DERMATOLOGY_MODEL_PATH
    dermatology_model_sha256: str = Field(default=MODEL_SHA256, pattern=r"^[0-9a-f]{64}$")

    @field_validator("cors_origins", mode="before")
    @classmethod
    def _split_origins(cls, value: object) -> object:
        if isinstance(value, str):
            return [origin.strip() for origin in value.split(",") if origin.strip()]
        return value


@lru_cache
def get_settings() -> Settings:
    return Settings()


def settings_from_request(request: Request) -> Settings:
    """FastAPI dependency: the settings the running app was created with."""
    return request.app.state.settings

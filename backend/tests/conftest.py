import pytest
from fastapi.testclient import TestClient

from app.core.config import Settings
from app.main import create_app


@pytest.fixture
def settings(tmp_path) -> Settings:
    # No dermatology model file: these tests exercise the placeholder even on a machine that has the model.
    return Settings(_env_file=None, environment="test", cors_origins=["http://localhost:5173"],
                    dermatology_model_path=tmp_path / "no-model.onnx")


@pytest.fixture
def client(settings: Settings) -> TestClient:
    return TestClient(create_app(settings))

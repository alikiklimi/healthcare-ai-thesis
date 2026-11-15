from app.core.config import Settings


def test_cors_origins_parsed_from_comma_separated_env(monkeypatch):
    monkeypatch.setenv("ALIK_CORS_ORIGINS", "http://a.test, http://b.test,")
    assert Settings(_env_file=None).cors_origins == ["http://a.test", "http://b.test"]


def test_invalid_environment_rejected(monkeypatch):
    import pytest
    from pydantic import ValidationError

    monkeypatch.setenv("ALIK_ENVIRONMENT", "staging")
    with pytest.raises(ValidationError):
        Settings(_env_file=None)

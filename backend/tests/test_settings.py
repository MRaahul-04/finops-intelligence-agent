from app.core.config import Settings


def test_cors_origins_accepts_comma_separated_env(monkeypatch):
    monkeypatch.setenv("FINOPS_CORS_ORIGINS", "http://localhost:3000,http://localhost:8000")

    settings = Settings(_env_file=None)

    assert settings.cors_origins == ["http://localhost:3000", "http://localhost:8000"]


def test_cors_origins_accepts_json_like_string(monkeypatch):
    monkeypatch.setenv("FINOPS_CORS_ORIGINS", '["http://localhost:3000","http://localhost:8000"]')

    settings = Settings(_env_file=None)

    assert settings.cors_origins == ["http://localhost:3000", "http://localhost:8000"]

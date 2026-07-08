from pathlib import Path

import pytest
from fastapi.testclient import TestClient


@pytest.fixture()
def client(monkeypatch: pytest.MonkeyPatch):
    tmp_root = Path.cwd() / ".tmp"
    tmp_root.mkdir(parents=True, exist_ok=True)
    db_path = tmp_root / "test_finops.db"
    if db_path.exists():
        db_path.unlink()

    monkeypatch.setenv("FINOPS_DATABASE_PATH", str(db_path))
    monkeypatch.setenv("FINOPS_ENABLE_CHROMA", "false")
    monkeypatch.setenv("FINOPS_ENABLE_OPENAI_SCORING", "false")
    monkeypatch.setenv("FINOPS_ACTION_AUTO_ENABLED", "false")

    from app.core.config import get_settings
    get_settings.cache_clear()

    from app.main import create_app

    app = create_app()
    with TestClient(app) as test_client:
        yield test_client

    if db_path.exists():
        db_path.unlink()

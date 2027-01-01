import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError

from app.core.config import Settings
from app.main import create_app


def test_browser_fixture_refuses_development_database_even_with_host_alias() -> None:
    import os
    import subprocess
    import sys

    from app.core.config import ROOT

    result = subprocess.run(
        [sys.executable, str(ROOT / "scripts/e2e_fixture.py"), "create"],
        capture_output=True,
        text=True,
        env={
            **os.environ,
            "DATABASE_URL": "postgresql+psycopg://unused@localhost:1/tableflow_test",
            "TEST_DATABASE_URL": "postgresql+psycopg://unused@127.0.0.1:1/tableflow_test",
        },
        timeout=15,
    )
    assert result.returncode == 1
    assert "must differ from development" in result.stderr


def test_public_and_liveness_do_not_require_database() -> None:
    with TestClient(create_app(Settings(_env_file=None))) as client:
        assert client.get("/health/live").json() == {"status": "alive"}
        response = client.get("/api/v1/public/info")
        assert response.json()["name"] == "Juniper Table"
        assert response.json()["timezone"] == "Asia/Kolkata"
        assert response.headers["cache-control"] == "no-store"
        assert "password" not in response.text.lower()


def test_unreachable_database_is_not_ready() -> None:
    settings = Settings(
        _env_file=None,
        database_url="postgresql+psycopg://invalid@127.0.0.1:1/unreachable",
    )
    with TestClient(create_app(settings)) as client:
        assert client.get("/health/ready").status_code == 503


@pytest.mark.parametrize(
    "overrides",
    [
        {"app_env": "production"},
        {"app_origin": "http://example.com"},
        {"app_origin": "http://localhost:3000/path"},
        {"database_url": "sqlite:///local.db"},
    ],
)
def test_unsafe_configuration_is_rejected(overrides: dict[str, str]) -> None:
    with pytest.raises(ValidationError):
        Settings(_env_file=None, **overrides)

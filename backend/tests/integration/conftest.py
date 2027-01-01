"""Each test owns a fresh schema in the explicitly selected local test database."""

import os
from collections.abc import Iterator
from pathlib import Path
from secrets import token_hex, token_urlsafe
from typing import Any
from uuid import uuid4

import pytest
from alembic import command
from alembic.config import Config
from dotenv import load_dotenv
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text
from sqlalchemy.engine import make_url

from app.cli import BRANCH_ID, ORG_ID, seed
from app.core.config import ROOT, Settings
from app.main import create_app
from app.modules.organization.models import Branch, Organization


@pytest.fixture
def database(monkeypatch: pytest.MonkeyPatch) -> Iterator[dict[str, Any]]:
    load_dotenv(ROOT / ".env", override=False)
    raw = os.environ.get("TEST_DATABASE_URL", "")
    if not raw:
        pytest.fail("TEST_DATABASE_URL is required; real PostgreSQL tests are not skipped.")
    url = make_url(raw)
    if (
        url.get_backend_name() != "postgresql"
        or url.host not in {"127.0.0.1", "localhost"}
        or url.database != "tableflow_test"
    ):
        pytest.fail("Refusing database outside the explicit localhost tableflow_test database.")
    dev = make_url(os.environ.get("DATABASE_URL", Settings().database_url))
    if (
        dev.host in {"localhost", "127.0.0.1"}
        and (url.port or 5432) == (dev.port or 5432)
        and url.database == dev.database
    ):
        pytest.fail("Test database must differ from development.")
    schema = "test_" + token_hex(8)
    admin = create_engine(raw, hide_parameters=True)
    with admin.begin() as db:
        # schema is generated internally from a fixed prefix and random hex, never user input.
        db.execute(text(f'CREATE SCHEMA "{schema}"'))
    scoped_url = url.update_query_dict({"options": f"-csearch_path={schema}"})
    monkeypatch.setenv("DATABASE_URL", scoped_url.render_as_string(hide_password=False))
    monkeypatch.setenv("APP_ENV", "test")
    config = Config(str(Path(__file__).resolve().parents[2] / "alembic.ini"))
    command.upgrade(config, "head")
    settings = Settings(app_env="test", login_limit=3)
    application = create_app(settings)
    factory = application.state.db
    password = token_urlsafe(24)
    seed(factory, {"owner": password, "kitchen": password})
    with factory.begin() as db:
        extra_org = Organization(id=uuid4(), name="Other fictional organization")
        db.add(extra_org)
        db.flush()
        other_branch = Branch(id=uuid4(), org_id=extra_org.id, slug="other", name="Other")
        sibling = Branch(id=uuid4(), org_id=ORG_ID, slug="sibling", name="Sibling")
        db.add_all([other_branch, sibling])
        db.flush()
        foreign_id, sibling_id = other_branch.id, sibling.id
    yield {
        "app": application,
        "factory": factory,
        "settings": settings,
        "password": password,
        "branch": BRANCH_ID,
        "foreign": foreign_id,
        "sibling": sibling_id,
        "config": config,
    }
    # Remove only this fixture's own schema, never databases/volumes or existing schemas.
    factory.kw["bind"].dispose()
    with admin.begin() as db:
        db.execute(text(f'DROP SCHEMA "{schema}" CASCADE'))
    admin.dispose()


@pytest.fixture
def client(database: dict[str, Any]) -> Iterator[TestClient]:
    with TestClient(database["app"]) as instance:
        yield instance

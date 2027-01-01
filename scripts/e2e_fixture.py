"""Create/remove only a generated browser-test schema in localhost tableflow_test."""

import json
import os
import re
import sys
from pathlib import Path
from secrets import token_hex, token_urlsafe

from app.cli import seed
from app.core.config import Settings
from app.core.db import session_factory
from app.modules.configuration.seed import seed_configuration
from dotenv import load_dotenv
from sqlalchemy import create_engine, text
from sqlalchemy.engine import make_url

ROOT = Path(__file__).resolve().parents[1]
load_dotenv(ROOT / ".env", override=False)


def main() -> None:
    raw = os.environ.get("TEST_DATABASE_URL", "")
    if not raw:
        raise SystemExit("TEST_DATABASE_URL is required.")
    url = make_url(raw)
    if (
        url.get_backend_name() != "postgresql"
        or url.host not in {"localhost", "127.0.0.1"}
        or url.database != "tableflow_test"
    ):
        raise SystemExit("Refusing browser fixtures outside localhost tableflow_test.")
    development = make_url(os.environ.get("DATABASE_URL", Settings().database_url))
    if (
        development.host in {"localhost", "127.0.0.1"}
        and (url.port or 5432) == (development.port or 5432)
        and url.database == development.database
    ):
        raise SystemExit("Browser test database must differ from development.")
    admin = create_engine(raw, hide_parameters=True)
    action = sys.argv[1]
    if action == "create":
        from alembic import command
        from alembic.config import Config

        schema = "e2e_" + token_hex(8)
        with admin.begin() as db:
            db.execute(text(f'CREATE SCHEMA "{schema}"'))
        scoped = url.update_query_dict({"options": f"-csearch_path={schema}"})
        os.environ["DATABASE_URL"] = scoped.render_as_string(hide_password=False)
        os.environ["APP_ENV"] = "test"
        command.upgrade(Config(str(ROOT / "backend/alembic.ini")), "head")
        password = token_urlsafe(24)
        factory = session_factory(Settings())
        seed(factory, {"owner": password, "manager": password, "kitchen": password})
        seed_configuration(factory, environment="test")
        factory.kw["bind"].dispose()
        print(
            json.dumps(
                {
                    "schema": schema,
                    "database_url": os.environ["DATABASE_URL"],
                    "password": password,
                }
            )
        )
    elif action == "drop":
        schema = sys.argv[2]
        if not re.fullmatch(r"e2e_[0-9a-f]{16}", schema):
            raise SystemExit("Refusing unrecognized fixture schema.")
        with admin.begin() as db:
            db.execute(text(f'DROP SCHEMA "{schema}" CASCADE'))
    else:
        raise SystemExit("Unknown fixture action.")
    admin.dispose()


if __name__ == "__main__":
    main()

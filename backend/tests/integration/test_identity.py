from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
from threading import Barrier
from typing import Any
from uuid import uuid4

import pytest
from alembic import command
from fastapi.testclient import TestClient
from sqlalchemy import inspect, select, text
from sqlalchemy.exc import IntegrityError

from app.cli import ORG_ID, seed
from app.core.security import digest, utcnow
from app.modules.identity.models import BranchGrant, LoginThrottle, Membership, StaffSession, User

ORIGIN = {"origin": "http://localhost:3000"}


def login(client: TestClient, database: dict[str, Any], role: str = "owner") -> str:
    csrf = client.get("/api/v1/auth/csrf").json()["csrf_token"]
    response = client.post(
        "/api/v1/auth/login",
        headers={**ORIGIN, "x-csrf-token": csrf},
        json={"email": f"{role}@juniper.example", "password": database["password"]},
    )
    assert response.status_code == 200, response.text
    return response.json()["csrf_token"]


def test_login_rotation_cookie_expiry_logout(client: TestClient, database: dict[str, Any]) -> None:
    assert client.get("/api/v1/me").status_code == 401
    client.get("/api/v1/auth/csrf")
    anonymous = client.cookies["tableflow_session"]
    csrf = login(client, database)
    raw = client.cookies["tableflow_session"]
    assert raw != anonymous
    me = client.get("/api/v1/me")
    assert me.status_code == 200
    assert len(me.json()["scopes"]) == 1
    assert me.json()["scopes"][0]["branch_id"] == str(database["branch"])
    assert "password" not in me.text and "csrf" not in me.text
    with database["factory"]() as db:
        session = db.get(StaffSession, digest(raw))
        assert session is not None
        assert session.token_hash != raw
        assert session.expires_at - session.created_at == timedelta(hours=8)
        assert db.get(StaffSession, digest(anonymous)).revoked_at is not None
    assert (
        client.post("/api/v1/auth/logout", headers={**ORIGIN, "x-csrf-token": csrf}).status_code
        == 204
    )
    assert "tableflow_session" not in client.cookies
    client.cookies.set("tableflow_session", raw)
    assert client.get("/api/v1/me").status_code == 401


def test_cookie_flags_and_origin_csrf_binding(client: TestClient, database: dict[str, Any]) -> None:
    response = client.get("/api/v1/auth/csrf")
    cookie = response.headers["set-cookie"].lower()
    assert "httponly" in cookie and "samesite=lax" in cookie and "path=/" in cookie
    token = response.json()["csrf_token"]
    payload = {"email": "owner@juniper.example", "password": database["password"]}
    for headers in (
        {},
        ORIGIN,
        {"origin": "http://evil.example", "x-csrf-token": token},
        {**ORIGIN, "x-csrf-token": "wrong"},
    ):
        assert client.post("/api/v1/auth/login", headers=headers, json=payload).status_code == 403
    with TestClient(database["app"]) as other:
        other.get("/api/v1/auth/csrf")
        assert (
            other.post(
                "/api/v1/auth/login", headers={**ORIGIN, "x-csrf-token": token}, json=payload
            ).status_code
            == 403
        )
    assert (
        client.get("/api/v1/auth/csrf", headers={"sec-fetch-site": "cross-site"}).status_code == 403
    )


def test_role_branch_and_organization_scope(client: TestClient, database: dict[str, Any]) -> None:
    login(client, database)
    assert client.get(f"/api/v1/branches/{database['branch']}/access-check").status_code == 200
    for branch in (database["foreign"], database["sibling"], uuid4()):
        assert client.get(f"/api/v1/branches/{branch}/access-check").status_code == 404
    with TestClient(database["app"]) as kitchen:
        login(kitchen, database, "kitchen")
        assert kitchen.get(f"/api/v1/branches/{database['branch']}/access-check").status_code == 403
        assert (
            kitchen.get(f"/api/v1/branches/{database['foreign']}/access-check").status_code == 404
        )


@pytest.mark.parametrize(
    "revoke", ["expiry", "user", "membership", "grant", "branch", "organization"]
)
def test_access_revocation_is_immediate(
    client: TestClient,
    database: dict[str, Any],
    revoke: str,
) -> None:
    login(client, database)
    with database["factory"].begin() as db:
        user = db.scalar(select(User).where(User.normalized_email == "owner@juniper.example"))
        if revoke == "expiry":
            session = db.get(StaffSession, digest(client.cookies["tableflow_session"]))
            session.created_at = utcnow() - timedelta(hours=9)
            session.expires_at = utcnow() - timedelta(seconds=1)
        elif revoke == "user":
            user.active = False
        elif revoke == "membership":
            db.scalar(select(Membership).where(Membership.user_id == user.id)).active = False
        elif revoke == "grant":
            member = db.scalar(select(Membership).where(Membership.user_id == user.id))
            grant = db.scalar(select(BranchGrant).where(BranchGrant.membership_id == member.id))
            db.delete(grant)
        elif revoke == "branch":
            from app.modules.organization.models import Branch

            db.get(Branch, database["branch"]).active = False
        else:
            from app.modules.organization.models import Organization

            db.get(Organization, ORG_ID).active = False
    assert client.get("/api/v1/me").status_code in (401, 403)


def test_cross_organization_grant_rejected_by_postgres(database: dict[str, Any]) -> None:
    with pytest.raises(IntegrityError), database["factory"].begin() as db:
        member = db.scalar(select(Membership).where(Membership.role == "owner"))
        db.add(BranchGrant(org_id=ORG_ID, membership_id=member.id, branch_id=database["foreign"]))
        db.flush()


def test_invalid_credentials_throttle_and_validation_redaction(
    client: TestClient,
    database: dict[str, Any],
    caplog: pytest.LogCaptureFixture,
) -> None:
    token = client.get("/api/v1/auth/csrf").json()["csrf_token"]
    headers = {**ORIGIN, "x-csrf-token": token}
    payload = {"email": "owner@juniper.example", "password": "synthetic-invalid-password"}
    for _ in range(3):
        assert client.post("/api/v1/auth/login", headers=headers, json=payload).status_code == 401
    response = client.post("/api/v1/auth/login", headers=headers, json=payload)
    assert response.status_code == 429 and response.headers["retry-after"] == "900"
    assert payload["password"] not in response.text + caplog.text
    invalid = client.post("/api/v1/auth/login", headers=headers, json={**payload, "role": "owner"})
    assert invalid.status_code == 422
    assert payload["password"] not in invalid.text
    with database["factory"]() as db:
        assert db.get(LoginThrottle, digest("email:" + payload["email"])).attempts == 3


def test_concurrent_login_throttle_is_atomic(database: dict[str, Any]) -> None:
    barrier = Barrier(6)

    def attempt(_: int) -> int:
        with TestClient(database["app"]) as client:
            csrf = client.get("/api/v1/auth/csrf").json()["csrf_token"]
            barrier.wait(timeout=15)
            return client.post(
                "/api/v1/auth/login",
                headers={**ORIGIN, "x-csrf-token": csrf},
                json={"email": "missing@juniper.example", "password": "invalid"},
            ).status_code

    with ThreadPoolExecutor(max_workers=6) as pool:
        statuses = list(pool.map(attempt, range(6)))
    assert statuses.count(401) == 3
    assert statuses.count(429) == 3


def test_readiness_schema_drift_and_seed_idempotence(
    client: TestClient, database: dict[str, Any]
) -> None:
    assert client.get("/health/ready").status_code == 200
    command.check(database["config"])
    with database["factory"]() as db:
        before = db.scalar(
            select(User.password_hash).where(User.normalized_email == "owner@juniper.example")
        )
    seed(database["factory"], {"owner": "different-unused-password"})
    with database["factory"]() as db:
        assert (
            db.scalar(
                select(User.password_hash).where(User.normalized_email == "owner@juniper.example")
            )
            == before
        )
    with database["factory"].begin() as db:
        db.execute(text("UPDATE alembic_version SET version_num='unknown'"))
    assert client.get("/health/ready").status_code == 503


def test_migration_rollback_reapply_in_fixture_schema(database: dict[str, Any]) -> None:
    # Only the test-owned disposable schema; never development/live data.
    command.downgrade(database["config"], "base")
    with database["factory"]() as db:
        assert "users" not in inspect(db.connection()).get_table_names()
    command.upgrade(database["config"], "head")
    command.check(database["config"])


def test_secure_cookie_configuration(database: dict[str, Any]) -> None:
    from app.main import create_app

    settings = database["settings"].model_copy(update={"cookie_secure": True})
    with TestClient(create_app(settings), base_url="https://localhost:3000") as client:
        response = client.get("/api/v1/auth/csrf")
        assert "; secure" in response.headers["set-cookie"].lower()


def test_throttle_window_reopens(client: TestClient, database: dict[str, Any]) -> None:
    csrf = client.get("/api/v1/auth/csrf").json()["csrf_token"]
    payload = {"email": "missing@juniper.example", "password": "invalid"}
    headers = {**ORIGIN, "x-csrf-token": csrf}
    for _ in range(3):
        assert client.post("/api/v1/auth/login", headers=headers, json=payload).status_code == 401
    assert client.post("/api/v1/auth/login", headers=headers, json=payload).status_code == 429
    with database["factory"].begin() as db:
        for bucket in db.scalars(select(LoginThrottle)):
            bucket.window_start = utcnow() - timedelta(minutes=16)
    assert client.post("/api/v1/auth/login", headers=headers, json=payload).status_code == 401


def test_expired_anonymous_csrf_and_public_registration_denied(
    client: TestClient,
    database: dict[str, Any],
) -> None:
    csrf = client.get("/api/v1/auth/csrf").json()["csrf_token"]
    with database["factory"].begin() as db:
        session = db.get(StaffSession, digest(client.cookies["tableflow_session"]))
        session.created_at = utcnow() - timedelta(hours=1)
        session.expires_at = utcnow() - timedelta(seconds=1)
    assert (
        client.post(
            "/api/v1/auth/login",
            headers={**ORIGIN, "x-csrf-token": csrf},
            json={"email": "owner@juniper.example", "password": database["password"]},
        ).status_code
        == 403
    )
    assert client.post("/api/v1/auth/register", json={"role": "owner"}).status_code == 404

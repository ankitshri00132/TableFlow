from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
from threading import Barrier
from typing import Any
from uuid import uuid4

import pytest
from alembic import command
from fastapi.testclient import TestClient
from sqlalchemy import func, inspect, select, text
from sqlalchemy.exc import IntegrityError

from app.cli import ORG_ID, seed
from app.core.security import digest, utcnow
from app.modules.catalog.models import MenuCategory, MenuItem
from app.modules.configuration.models import ConfigurationAudit, MutationReplay
from app.modules.configuration.seed import seed_configuration
from app.modules.floor.models import DiningArea, DiningTable
from app.modules.identity.models import BranchGrant, Membership, StaffSession, User
from app.modules.organization.configuration_models import BranchProfile, ServiceException

ORIGIN = {"origin": "http://localhost:3000"}


def login(client: TestClient, database: dict[str, Any], role: str = "owner") -> None:
    csrf = client.get("/api/v1/auth/csrf").json()["csrf_token"]
    assert (
        client.post(
            "/api/v1/auth/login",
            headers={**ORIGIN, "x-csrf-token": csrf},
            json={"email": f"{role}@juniper.example", "password": database["password"]},
        ).status_code
        == 200
    )


def write(
    client: TestClient,
    path: str,
    payload: dict[str, Any],
    *,
    method: str = "POST",
    key: str | None = None,
) -> Any:
    csrf = client.get("/api/v1/auth/csrf").json()["csrf_token"]
    return client.request(
        method,
        path,
        headers={**ORIGIN, "x-csrf-token": csrf, "idempotency-key": key or str(uuid4())},
        json=payload,
    )


@pytest.fixture
def configured(database: dict[str, Any]) -> dict[str, Any]:
    seed(database["factory"], {"manager": database["password"]})
    seed_configuration(database["factory"], environment="test")
    return database


def test_public_seed_persistence_visibility_and_sanitized_dto(
    client: TestClient, configured: dict[str, Any]
) -> None:
    menu = client.get("/api/v1/public/branches/juniper-table/menu")
    assert menu.status_code == 200
    categories = menu.json()["categories"]
    assert [c["name"] for c in categories] == [
        "Indian",
        "Italian",
        "Continental",
        "Asian",
        "Desserts",
        "Beverages",
    ]
    items = [i for c in categories for i in c["items"]]
    assert len(items) == 28
    assert next(i for i in items if i["name"] == "Thai Green Curry")["available"] is False
    assert next(i for i in items if i["name"] == "Margherita Pizza")["image_asset"] == "pizza.jpg"
    assert all(type(i["price_paise"]) is int for i in items)
    for secret in ("org_id", "branch_id", "actor_id", "version", "created_at", "normalized_name"):
        assert secret not in menu.text
    info = client.get("/api/v1/public/branches/juniper-table").json()
    assert info["address"] == "Noida, Uttar Pradesh, India"
    assert info["phone"] == "+91 XXXXX XXXXX"
    assert info["weekly"][0] == {"weekday": 0, "opens_at": "12:00:00", "closes_at": "16:00:00"}
    with configured["factory"]() as db:
        assert db.scalar(select(func.count()).select_from(DiningTable)) == 12
        assert db.scalar(select(func.sum(DiningTable.capacity))) == 42
        assert db.execute(text("SELECT count(*) FROM booking_policies")).scalar_one() == 0


@pytest.mark.parametrize(
    "kind,payload",
    [
        ("areas", {"name": "Extra area"}),
        ("tables", {"area_id": str(uuid4()), "label": "Z", "capacity": 2}),
        ("menu/categories", {"name": "Extra category"}),
        ("menu/items", {"category_id": str(uuid4()), "name": "Extra dish", "price_paise": 25000}),
        ("hours/exceptions", {"local_date": "2027-01-04", "closed": True}),
    ],
)
def test_resource_permissions_and_foreign_scope(
    client: TestClient, configured: dict[str, Any], kind: str, payload: dict[str, Any]
) -> None:
    branch = configured["branch"]
    path = f"/api/v1/branches/{branch}/{kind}"
    assert client.get(path).status_code == 401
    login(client, configured, "kitchen")
    assert client.get(path).status_code == 403
    assert write(client, path, payload).status_code == 403
    for role in ("owner", "manager"):
        with TestClient(configured["app"]) as actor:
            login(actor, configured, role)
            assert actor.get(path).status_code == 200
            for other in (configured["sibling"], configured["foreign"]):
                foreign = f"/api/v1/branches/{other}/{kind}"
                assert actor.get(foreign).status_code == 404
                assert write(actor, foreign, payload).status_code == 404


def test_manager_scoped_changes_profile_owner_only(
    client: TestClient, configured: dict[str, Any]
) -> None:
    login(client, configured, "manager")
    base = f"/api/v1/branches/{configured['branch']}"
    assert write(client, base + "/areas", {"name": "Manager area"}).status_code == 201
    assert (
        write(
            client,
            base + "/settings",
            {"expected_version": 1, "address": "Changed"},
            method="PATCH",
        ).status_code
        == 403
    )
    assert client.get(base + "/access-check").status_code == 403
    assert (
        write(
            client, base + "/hours", {"expected_version": 1, "weekly": []}, method="PATCH"
        ).status_code
        == 200
    )
    assert client.post("/api/v1/auth/register", json={"role": "owner"}).status_code == 404


def test_menu_audit_replay_stale_archive_restore_and_parent_rules(
    client: TestClient, configured: dict[str, Any]
) -> None:
    login(client, configured)
    base = f"/api/v1/branches/{configured['branch']}/menu"
    category = write(client, base + "/categories", {"name": "Sample"}).json()
    payload = {"category_id": category["id"], "name": "Test Dish", "price_paise": 25000}
    response = write(client, base + "/items", payload, key="double-submit")
    assert response.status_code == 201, response.text
    item = response.json()
    assert write(client, base + "/items", payload, key="double-submit").json() == item
    assert (
        write(
            client, base + "/items", {**payload, "price_paise": 27500}, key="double-submit"
        ).status_code
        == 409
    )
    path = base + "/items/" + item["id"]
    changed = write(
        client,
        path,
        {"expected_version": 1, "price_paise": 27500, "available": False},
        method="PATCH",
        key="price-edit",
    )
    assert changed.status_code == 200, changed.text
    assert changed.json()["version"] == 2
    assert (
        write(
            client,
            path,
            {"expected_version": 1, "price_paise": 27500, "available": False},
            method="PATCH",
            key="price-edit",
        ).json()
        == changed.json()
    )
    assert (
        write(
            client, path, {"expected_version": 1, "price_paise": 30000}, method="PATCH"
        ).status_code
        == 409
    )
    assert (
        write(
            client,
            base + "/categories/" + category["id"],
            {"expected_version": 1, "archived": True},
            method="PATCH",
        ).status_code
        == 409
    )
    assert (
        write(client, path, {"expected_version": 2, "archived": True}, method="PATCH").status_code
        == 200
    )
    assert (
        write(
            client,
            base + "/categories/" + category["id"],
            {"expected_version": 1, "archived": True},
            method="PATCH",
        ).status_code
        == 200
    )
    assert (
        write(client, path, {"expected_version": 3, "archived": False}, method="PATCH").status_code
        == 409
    )
    assert write(client, base + "/items", payload).status_code == 409
    assert (
        write(
            client,
            base + "/categories/" + category["id"],
            {"expected_version": 2, "archived": False},
            method="PATCH",
        ).status_code
        == 200
    )
    assert (
        write(client, path, {"expected_version": 3, "archived": False}, method="PATCH").status_code
        == 200
    )
    public = client.get("/api/v1/public/branches/juniper-table/menu").json()
    assert (
        next(c for c in public["categories"] if c["name"] == "Sample")["items"][0]["price_paise"]
        == 27500
    )
    with configured["factory"]() as db:
        audits = db.scalars(
            select(ConfigurationAudit).where(ConfigurationAudit.object_id == item["id"])
        ).all()
        assert len(audits) == 4
        assert audits[1].before["price_paise"] == 25000
        assert audits[1].after["price_paise"] == 27500
        assert all(a.actor_id and a.correlation_id for a in audits)
        assert (
            db.scalar(
                select(func.count())
                .select_from(MutationReplay)
                .where(MutationReplay.key == "double-submit")
            )
            == 1
        )


def test_hours_exceptions_atomic_validation_and_table_parent(
    client: TestClient, configured: dict[str, Any]
) -> None:
    login(client, configured)
    base = f"/api/v1/branches/{configured['branch']}"
    before = client.get(base + "/hours").json()
    bad = {
        "expected_version": before["version"],
        "weekly": [{"weekday": 0, "opens_at": "14:00", "closes_at": "13:00"}],
    }
    assert write(client, base + "/hours", bad, method="PATCH").status_code == 422
    assert client.get(base + "/hours").json() == before
    closure = write(
        client, base + "/hours/exceptions", {"local_date": "2027-01-04", "closed": True}
    )
    assert closure.status_code == 201, closure.text
    exception = closure.json()
    replacement = write(
        client,
        base + "/hours/exceptions/" + exception["id"],
        {
            "expected_version": 1,
            "closed": False,
            "intervals": [{"opens_at": "13:00", "closes_at": "15:00"}],
        },
        method="PATCH",
    )
    assert replacement.status_code == 200, replacement.text
    assert (
        write(
            client, base + "/hours/exceptions", {"local_date": "2027-01-04", "closed": True}
        ).status_code
        == 409
    )
    area = client.get(base + "/areas").json()["items"][0]
    assert (
        write(
            client,
            base + "/areas/" + area["id"],
            {"expected_version": 1, "active": False},
            method="PATCH",
        ).status_code
        == 409
    )
    empty = write(client, base + "/areas", {"name": "Empty", "active": False}).json()
    assert (
        write(
            client, base + "/tables", {"area_id": empty["id"], "label": "Inactive", "capacity": 2}
        ).status_code
        == 409
    )


def test_csrf_replay_revocation_validation_and_no_policy_endpoints(
    client: TestClient, configured: dict[str, Any]
) -> None:
    login(client, configured)
    base = f"/api/v1/branches/{configured['branch']}"
    for endpoint, payload in (
        ("areas", {"name": "Secure"}),
        ("settings", {"expected_version": 1, "phone": "placeholder"}),
        ("hours", {"expected_version": 1, "weekly": []}),
    ):
        method = "POST" if endpoint == "areas" else "PATCH"
        assert client.request(method, base + "/" + endpoint, json=payload).status_code == 403
        token = client.get("/api/v1/auth/csrf").json()["csrf_token"]
        assert (
            client.request(
                method,
                base + "/" + endpoint,
                headers={
                    "origin": "http://evil.example",
                    "x-csrf-token": token,
                    "idempotency-key": "secure",
                },
                json=payload,
            ).status_code
            == 403
        )
    assert (
        write(client, base + "/areas", {"name": "Secure", "org_id": str(ORG_ID)}).status_code == 422
    )
    assert write(client, base + "/areas", {"name": "Secure"}, key="revoke").status_code == 201
    with configured["factory"].begin() as db:
        session = db.get(StaffSession, digest(client.cookies["tableflow_session"]))
        session.expires_at = utcnow() - timedelta(seconds=1)
        session.created_at = utcnow() - timedelta(hours=9)
    assert client.get(base + "/areas").status_code == 401
    assert client.get(base + "/booking-policies/current").status_code == 401


def test_m2_router_has_no_policy_endpoints(database: dict[str, Any]) -> None:
    from fastapi import FastAPI

    from app.modules.configuration.routes import router
    from app.modules.identity.routes import router as identity_router

    command.downgrade(database["config"], "0002_configuration")
    m2 = FastAPI()
    m2.include_router(router)
    m2.include_router(identity_router)
    assert "/api/v1/branches/{branch_id}/hours" in m2.openapi()["paths"]
    with TestClient(m2) as client:
        base = f"/api/v1/branches/{database['branch']}"
        assert client.get(base + "/booking-policies/current").status_code == 404
        assert client.post(base + "/booking-policies", json={}).status_code == 404


def test_postgres_scope_constraints_and_normalized_uniqueness(configured: dict[str, Any]) -> None:
    factory = configured["factory"]
    with factory() as db:
        area = db.scalar(select(DiningArea))
        category = db.scalar(select(MenuCategory))
        area_id, category_id = area.id, category.id
    for model, values in (
        (DiningTable, dict(area_id=area_id, label="X", normalized_label="x", capacity=2)),
        (MenuItem, dict(category_id=category_id, name="X", normalized_name="x", price_paise=100)),
    ):
        with pytest.raises(IntegrityError), factory.begin() as db:
            db.add(model(org_id=ORG_ID, branch_id=configured["sibling"], **values))
            db.flush()
    with pytest.raises(IntegrityError), factory.begin() as db:
        db.add(
            ServiceException(
                org_id=ORG_ID,
                branch_id=configured["foreign"],
                local_date="2027-01-04",
                closed=True,
                intervals=[],
            )
        )
        db.flush()
    with pytest.raises(IntegrityError), factory.begin() as db:
        db.add(
            DiningArea(
                org_id=ORG_ID,
                branch_id=configured["branch"],
                name=" MAIN HALL ",
                normalized_name="main hall",
            )
        )
        db.flush()


def test_seed_rerun_preserves_edits_archive_credentials_and_grants(
    configured: dict[str, Any],
) -> None:
    factory = configured["factory"]
    with factory.begin() as db:
        item = db.scalar(select(MenuItem).where(MenuItem.name == "Margherita Pizza"))
        item.price_paise, item.archived = 77700, True
        profile = db.scalar(select(BranchProfile))
        profile.address = "Owner edited location"
        count = db.scalar(select(func.count()).select_from(ConfigurationAudit))
        users = [(u.id, u.password_hash) for u in db.scalars(select(User)).all()]
        grants = db.scalar(select(func.count()).select_from(BranchGrant))
    seed_configuration(factory, environment="test")
    with factory() as db:
        item = db.scalar(select(MenuItem).where(MenuItem.name == "Margherita Pizza"))
        assert item.price_paise == 77700 and item.archived
        assert db.scalar(select(BranchProfile)).address == "Owner edited location"
        assert db.scalar(select(func.count()).select_from(ConfigurationAudit)) == count
        assert [(u.id, u.password_hash) for u in db.scalars(select(User)).all()] == users
        assert db.scalar(select(func.count()).select_from(BranchGrant)) == grants
    with pytest.raises(ValueError):
        seed_configuration(factory, environment="production")


def test_independent_connection_races_conflicts_and_duplicate_effects(
    configured: dict[str, Any],
) -> None:
    base = f"/api/v1/branches/{configured['branch']}/menu/categories"
    with TestClient(configured["app"]) as owner:
        login(owner, configured)
        category = write(owner, base, {"name": "Race"}).json()

    clients = [TestClient(configured["app"]) for _ in range(2)]
    for c in clients:
        login(c, configured)

    def race(update: bool) -> list[int]:
        barrier = Barrier(2)
        # Prepare independent sessions/tokens before synchronization.
        headers = []
        for c in clients:
            token = c.get("/api/v1/auth/csrf").json()["csrf_token"]
            headers.append(
                {
                    **ORIGIN,
                    "x-csrf-token": token,
                    "idempotency-key": str(uuid4()) if update else "same-race-key",
                }
            )

        def request(i: int) -> int:
            barrier.wait(timeout=10)
            response = clients[i].request(
                "PATCH" if update else "POST",
                base + ("/" + category["id"] if update else ""),
                headers=headers[i],
                json={"expected_version": 1, "name": f"Race edit {i}"}
                if update
                else {"name": "Same create"},
            )
            return response.status_code

        with ThreadPoolExecutor(max_workers=2) as pool:
            return list(pool.map(request, range(2)))

    assert sorted(race(True)) == [200, 409]
    assert race(False) == [201, 201]
    for c in clients:
        c.close()
    with configured["factory"]() as db:
        assert (
            db.scalar(
                select(func.count())
                .select_from(MenuCategory)
                .where(MenuCategory.name == "Same create")
            )
            == 1
        )
        assert (
            db.scalar(
                select(func.count())
                .select_from(MutationReplay)
                .where(MutationReplay.key == "same-race-key")
            )
            == 1
        )


def test_populated_m1_upgrade_preserves_accounts_sessions_and_no_policy(
    database: dict[str, Any],
) -> None:
    config = database["config"]
    command.downgrade(config, "0001_foundation")
    with TestClient(database["app"]) as client:
        login(client, database)
        before = client.get("/api/v1/me").json()
        command.upgrade(config, "0002_configuration")
        assert client.get("/api/v1/me").json() == before
        seed_configuration(database["factory"], environment="test")
        with database["factory"]() as db:
            assert not any("polic" in t for t in inspect(db.connection()).get_table_names())
        command.upgrade(config, "head")
        assert client.get("/api/v1/me").json() == before
        assert client.get("/health/ready").status_code == 200
        command.check(config)
        with database["factory"]() as db:
            assert "booking_policies" in inspect(db.connection()).get_table_names()
            assert db.execute(text("SELECT count(*) FROM booking_policies")).scalar_one() == 0


def test_manager_downgrade_refuses_without_deleting_data(configured: dict[str, Any]) -> None:
    with pytest.raises(RuntimeError, match="manager"):
        command.downgrade(configured["config"], "0001_foundation")
    with configured["factory"]() as db:
        assert db.scalar(select(func.count()).select_from(MenuItem)) == 28
        assert db.scalar(select(Membership).where(Membership.role == "manager")) is not None


def test_unconfigured_public_data_and_nested_foreign_ids(
    client: TestClient, database: dict[str, Any]
) -> None:
    assert client.get("/api/v1/public/branches/juniper-table/menu").json() == {"categories": []}
    info = client.get("/api/v1/public/branches/juniper-table").json()
    assert info["hours_configured"] is False and info["weekly"] == []
    assert info["address"] == ""
    login(client, database)
    base = f"/api/v1/branches/{database['branch']}"
    with database["factory"].begin() as db:
        foreign_area = DiningArea(
            org_id=ORG_ID,
            branch_id=database["sibling"],
            name="Sibling area",
            normalized_name="sibling area",
        )
        foreign_category = MenuCategory(
            org_id=ORG_ID,
            branch_id=database["sibling"],
            name="Sibling menu",
            normalized_name="sibling menu",
        )
        db.add_all([foreign_area, foreign_category])
        db.flush()
        area_id, category_id = foreign_area.id, foreign_category.id
    for kind, identifier, payload in (
        ("areas", area_id, {"expected_version": 1, "name": "Tampered"}),
        ("menu/categories", category_id, {"expected_version": 1, "name": "Tampered"}),
    ):
        assert client.get(f"{base}/{kind}/{identifier}").status_code == 404
        assert (
            write(client, f"{base}/{kind}/{identifier}", payload, method="PATCH").status_code == 404
        )
    assert (
        write(
            client, base + "/tables", {"area_id": str(area_id), "label": "Tamper", "capacity": 2}
        ).status_code
        == 404
    )
    assert (
        write(
            client,
            base + "/menu/items",
            {"category_id": str(category_id), "name": "Tamper", "price_paise": 100},
        ).status_code
        == 404
    )
    assert client.get(base + "/menu/items?limit=101").status_code == 422
    assert client.get(base + "/menu/items?offset=-1").status_code == 422


@pytest.mark.parametrize("revoke", ["grant", "user", "role", "branch"])
def test_configuration_replay_rechecks_current_access(
    client: TestClient, database: dict[str, Any], revoke: str
) -> None:
    from app.modules.organization.models import Branch

    login(client, database)
    path = f"/api/v1/branches/{database['branch']}/areas"
    payload = {"name": "Replay access"}
    assert write(client, path, payload, key="access-replay").status_code == 201
    csrf = client.get("/api/v1/auth/csrf").json()["csrf_token"]
    with database["factory"].begin() as db:
        member = db.scalar(select(Membership).where(Membership.role == "owner"))
        if revoke == "grant":
            db.delete(db.scalar(select(BranchGrant).where(BranchGrant.membership_id == member.id)))
        elif revoke == "user":
            db.get(User, member.user_id).active = False
        elif revoke == "role":
            member.role = "kitchen"
        else:
            db.get(Branch, database["branch"]).active = False
    response = client.post(
        path,
        headers={**ORIGIN, "x-csrf-token": csrf, "idempotency-key": "access-replay"},
        json=payload,
    )
    assert response.status_code == {"grant": 404, "user": 401, "role": 403, "branch": 404}[revoke]
    with database["factory"]() as db:
        assert db.scalar(select(func.count()).select_from(MutationReplay)) == 1


def test_category_archive_races_item_create_without_invalid_child(
    configured: dict[str, Any],
) -> None:
    base = f"/api/v1/branches/{configured['branch']}/menu"
    with TestClient(configured["app"]) as initial:
        login(initial, configured)
        category = write(initial, base + "/categories", {"name": "Parent race"}).json()
    clients = [TestClient(configured["app"]) for _ in range(2)]
    headers = []
    for client in clients:
        login(client, configured)
        csrf = client.get("/api/v1/auth/csrf").json()["csrf_token"]
        headers.append({**ORIGIN, "x-csrf-token": csrf, "idempotency-key": str(uuid4())})
    barrier = Barrier(2)

    def race(index: int) -> int:
        barrier.wait(timeout=10)
        if index == 0:
            return (
                clients[index]
                .patch(
                    base + "/categories/" + category["id"],
                    headers=headers[index],
                    json={"expected_version": 1, "archived": True},
                )
                .status_code
            )
        return (
            clients[index]
            .post(
                base + "/items",
                headers=headers[index],
                json={"category_id": category["id"], "name": "Racing dish", "price_paise": 25000},
            )
            .status_code
        )

    try:
        with ThreadPoolExecutor(max_workers=2) as pool:
            results = list(pool.map(race, range(2)))
        assert results in ([200, 409], [409, 201])
        with configured["factory"]() as db:
            row = db.get(MenuCategory, category["id"])
            child = db.scalar(select(MenuItem).where(MenuItem.category_id == category["id"]))
            assert not (row.archived and child is not None and not child.archived)
    finally:
        for client in clients:
            client.close()

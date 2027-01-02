from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime, timedelta
from threading import Barrier, Event
from typing import Any
from uuid import uuid4

import pytest
from alembic import command
from fastapi.testclient import TestClient
from pydantic import SecretStr
from sqlalchemy import func, select, text, update
from sqlalchemy.exc import DBAPIError, IntegrityError
from test_configuration import login, write

from app.cli import seed
from app.main import create_app
from app.modules.configuration import service as configuration
from app.modules.configuration.models import ConfigurationAudit, MutationReplay
from app.modules.configuration.seed import seed_configuration
from app.modules.floor.models import DiningTable
from app.modules.organization.models import Branch
from app.modules.reservations import routes, security, service
from app.modules.reservations.maintenance import scrub_contacts
from app.modules.reservations.models import (
    Allocation,
    BookingPolicy,
    GuestSession,
    Reservation,
    ReservationAudit,
    ReservationContact,
    ReservationReplay,
)
from app.modules.reservations.schemas import Terms

PUBLIC = "/api/v1/public/branches/juniper-table"
DAY = "2027-02-02"
CONTACT = {
    "name": "Fictional Diner",
    "phone": "0000000000",
    "notes": "Sample request",
    "acknowledged": True,
}
ORIGIN = "http://localhost:3000"


@pytest.fixture
def demo(database: dict[str, Any], monkeypatch: pytest.MonkeyPatch) -> dict[str, Any]:
    now = [datetime(2027, 2, 1, 6, tzinfo=UTC)]
    for module in (routes, security, configuration):
        monkeypatch.setattr(module, "utcnow", lambda: now[0])
    seed(database["factory"], {"manager": database["password"]})
    seed_configuration(database["factory"], environment="test")
    settings = database["settings"].model_copy(
        update={
            "reservation_demo_enabled": True,
            "reservation_demo_secret": SecretStr("test-only-" * 4),
        }
    )
    return {
        **database,
        "app": create_app(settings),
        "settings": settings,
        "now": now,
        "base": f"/api/v1/branches/{database['branch']}",
    }


@pytest.fixture
def owner(demo: dict[str, Any]):
    with TestClient(demo["app"]) as client:
        login(client, demo)
        yield client


def publish(client: TestClient, demo: dict[str, Any], version: int = 0, *, key: str | None = None):
    return write(
        client,
        demo["base"] + "/booking-policies",
        {"expected_version": version, "terms": Terms().model_dump()},
        key=key,
    )


def availability(client: TestClient, day: str = DAY, party: int = 6) -> dict[str, Any]:
    response = client.get(PUBLIC + "/availability", params={"date": day, "party_size": party})
    assert response.status_code == 200, response.text
    return response.json()


def select_slot(data: dict[str, Any], start: str = "12:00", party: int = 6) -> dict[str, Any]:
    slot = next(slot for slot in data["slots"] if slot["starts_at"][11:16] == start)
    return {
        **{
            name: data[name] for name in ("policy_version", "schedule_version", "exception_version")
        },
        "starts_at": slot["starts_at"],
        "party_size": party,
    }


def guest_headers(client: TestClient) -> dict[str, str]:
    response = client.get(PUBLIC + "/reservations/session")
    assert response.status_code == 200, response.text
    cookie = response.headers["set-cookie"].lower()
    assert "httponly" in cookie and "samesite=lax" in cookie and "max-age=86400" in cookie
    return {"origin": ORIGIN, "x-csrf-token": response.json()["csrf_token"]}


def guest_post(
    client: TestClient,
    headers: dict[str, str],
    action: str,
    payload: dict[str, Any],
    key: str | None = None,
):
    return client.post(
        PUBLIC + "/reservations/" + action,
        headers={**headers, "idempotency-key": key or str(uuid4())},
        json=payload,
    )


def phone(
    owner: TestClient, demo: dict[str, Any], selection: dict[str, Any], *, key: str | None = None
):
    return write(owner, demo["base"] + "/reservations", {**selection, "contact": CONTACT}, key=key)


def test_contact_validation_and_normalization_in_both_booking_flows(demo, owner):
    assert publish(owner, demo).status_code == 201
    desk = demo["base"] + "/reservations"
    with TestClient(demo["app"]) as guest:
        headers = guest_headers(guest)
        options = availability(guest)
        selection = select_slot(options)
        hold = guest_post(guest, headers, "holds", selection)
        assert hold.status_code == 201
        confirm = hold.json()["handle"] + "/confirm"
        for invalid in (
            "",
            "000000000",
            "00000000000",
            "000000000a",
            "00000-0000",
            "00000 0000",
            " 0000000000",
            "0000000000\n",
            "+910000000000",
            "００００００００００",
            1000000000,
        ):
            contact = {**CONTACT, "phone": invalid}
            for response in (
                guest_post(guest, headers, confirm, contact),
                write(owner, desk, {**selection, "contact": contact}),
            ):
                assert response.status_code == 422
                assert response.json()["message"] == "Enter exactly 10 digits (0–9) after +91."

        with demo["factory"]() as db:
            assert db.scalar(select(func.count()).select_from(ReservationContact)) == 0
            assert db.scalar(select(func.count()).select_from(Reservation)) == 1

        web = guest_post(guest, headers, confirm, CONTACT)
        assert web.status_code == 200
        assert (
            owner.get(f"{desk}/{web.json()['handle']}").json()["contact"]["phone"]
            == "+910000000000"
        )
        # Simulate a contact saved with the old format in this isolated schema.
        with demo["factory"].begin() as db:
            db.execute(update(ReservationContact).values(phone="00000-00000"))

        booked = phone(owner, demo, select_slot(options, start="18:00"))
        assert booked.status_code == 201
        assert owner.get(f"{desk}/{booked.json()['handle']}").json()["contact"]["phone"] == (
            "+910000000000"
        )
        assert (
            owner.get(f"{desk}/{web.json()['handle']}").json()["contact"]["phone"] == "00000-00000"
        )


def test_activation_and_policy_versions(demo, owner):
    assert (
        owner.get(PUBLIC + f"/availability?date={DAY}&party_size=2").json()["code"]
        == "policy_unpublished"
    )
    assert publish(owner, demo, key="publish").status_code == 201
    assert publish(owner, demo, key="publish").json()["version"] == 1
    assert publish(owner, demo).status_code == 409
    with TestClient(demo["app"]) as diner:
        headers = guest_headers(diner)
        observed = select_slot(availability(diner))
        held = guest_post(diner, headers, "holds", observed).json()
        assert publish(owner, demo, 1).json()["version"] == 2
        assert guest_post(diner, headers, "holds", observed).json()["code"] == "stale_availability"
        confirmed = guest_post(diner, headers, held["handle"] + "/confirm", CONTACT)
        assert confirmed.status_code == 200, confirmed.text
        assert confirmed.json()["policy_version"] == 1
        for env in ("production", "development"):
            settings = demo["settings"].model_copy(
                update={
                    "app_env": env,
                    "reservation_demo_enabled": env == "production",
                }
            )
            with TestClient(create_app(settings)) as inactive:
                assert (
                    inactive.get(PUBLIC + f"/availability?date={DAY}&party_size=2").status_code
                    == 404
                )
        # A new policy version with a future paid mode fails closed even for existing holds.
        with demo["factory"].begin() as db:
            branch = db.get(Branch, demo["branch"])
            db.add(
                BookingPolicy(
                    org_id=branch.org_id,
                    branch_id=branch.id,
                    version=3,
                    terms={**Terms().model_dump(), "mode": "deposit_required"},
                    published_at=demo["now"][0],
                )
            )
        assert diner.get(PUBLIC + f"/availability?date={DAY}&party_size=2").status_code == 404
        assert guest_post(diner, headers, held["handle"] + "/confirm", CONTACT).status_code == 404
    with pytest.raises(DBAPIError, match="immutable"), demo["factory"].begin() as db:
        db.execute(update(BookingPolicy).values(version=99))


def test_calendar_capacity_and_exact_adjacent_constraint(demo, owner):
    assert publish(owner, demo).status_code == 201
    data = availability(owner)
    times = [s["starts_at"][11:16] for s in data["slots"]]
    assert times == [
        "12:00",
        "12:30",
        "13:00",
        "13:30",
        "14:00",
        "18:00",
        "18:30",
        "19:00",
        "19:30",
        "20:00",
        "20:30",
        "21:00",
    ]
    assert availability(owner, "2027-03-03")["slots"]
    assert not availability(owner, "2027-03-04")["slots"]
    assert availability(owner, party=7)["oversized"]
    body = select_slot(data)
    assert phone(owner, demo, {**body, "starts_at": DAY + "T14:30:00+05:30"}).status_code == 422
    assert phone(owner, demo, {**body, "party_size": 7}).status_code == 422
    assert phone(owner, demo, body).json()["table"] == "T12"
    assert phone(owner, demo, select_slot(data, "12:30")).status_code == 409
    # A dated replacement beginning 13:45 anchors a new grid exactly at the first occupied end.
    response = write(
        owner,
        demo["base"] + "/hours/exceptions",
        {
            "local_date": DAY,
            "closed": False,
            "intervals": [
                {"opens_at": "12:00", "closes_at": "13:45"},
                {"opens_at": "13:45", "closes_at": "16:00"},
            ],
        },
    )
    assert response.status_code == 201, response.text
    second = phone(owner, demo, select_slot(availability(owner), "13:45"))
    assert second.status_code == 201, second.text
    second_id = second.json()["handle"]
    with pytest.raises(IntegrityError) as exc, demo["factory"].begin() as db:
        db.execute(
            text(
                "UPDATE reservation_allocations SET starts_at = starts_at - interval '1 second' "
                "WHERE reservation_id = :id"
            ),
            {"id": second_id},
        )
    assert exc.value.orig.sqlstate == "23P01"
    with pytest.raises(IntegrityError) as scoped_exc, demo["factory"].begin() as db:
        db.execute(
            text(
                "UPDATE reservation_allocations SET branch_id = :branch_id "
                "WHERE reservation_id = :id"
            ),
            {"branch_id": demo["sibling"], "id": second_id},
        )
    assert scoped_exc.value.orig.sqlstate == "23503"
    with demo["factory"].begin() as db:
        assert (
            db.scalar(
                text(
                    "SELECT extnamespace::regnamespace::text FROM pg_extension "
                    "WHERE extname = 'btree_gist'"
                )
            )
            == "public"
        )


@pytest.mark.parametrize("phone_race", [False, True])
def test_last_table_races_with_independent_connections(demo, owner, phone_race):
    assert publish(owner, demo).status_code == 201
    body = select_slot(availability(owner))
    with TestClient(demo["app"]) as a, TestClient(demo["app"]) as b:
        a_headers = guest_headers(a)
        b_headers = guest_headers(b) if not phone_race else None
        if phone_race:
            login(b, demo, "manager")
        barrier = Barrier(2)

        def web():
            barrier.wait(timeout=5)
            return guest_post(a, a_headers, "holds", body)

        def competitor():
            barrier.wait(timeout=5)
            if b_headers is not None:
                return guest_post(b, b_headers, "holds", body)
            return phone(b, demo, body)

        with ThreadPoolExecutor(2) as pool:
            one, two = pool.submit(web), pool.submit(competitor)
            responses = [one.result(timeout=20), two.result(timeout=20)]
        assert sorted(r.status_code for r in responses) == [201, 409], [r.text for r in responses]
    with demo["factory"]() as db:
        for entity in (Reservation, Allocation, ReservationReplay):
            assert db.scalar(select(func.count()).select_from(entity)) == 1
        assert (
            db.scalar(
                select(func.count())
                .select_from(ReservationAudit)
                .where(
                    ReservationAudit.reservation_id.is_not(None),
                )
            )
            == 1
        )


def test_retry_expiry_and_csrf(demo, owner):
    assert publish(owner, demo).status_code == 201
    with TestClient(demo["app"]) as a, TestClient(demo["app"]) as b:
        one, two = guest_headers(a), guest_headers(b)
        body = select_slot(availability(a))
        assert (
            guest_post(a, {**one, "origin": "https://example.invalid"}, "holds", body).status_code
            == 403
        )
        hold = guest_post(a, one, "holds", body, "first").json()
        endpoint = hold["handle"] + "/confirm"
        assert guest_post(a, one, "holds", body, "first").json()["handle"] == hold["handle"]
        assert (
            guest_post(a, one, "holds", {**body, "party_size": 4}, "first").json()["code"]
            == "idempotency_mismatch"
        )
        assert guest_post(a, one, "holds", body).json()["code"] == "hold_exists"
        assert b.get(PUBLIC + "/reservations/" + hold["handle"]).status_code == 404
        assert guest_post(b, two, endpoint, CONTACT).status_code == 404
        demo["now"][0] = datetime.fromisoformat(hold["expires_at"])
        allocated = guest_post(b, two, "holds", body)
        assert allocated.status_code == 201, allocated.text
        assert guest_post(a, one, "holds", body, "first").json()["state"] == "EXPIRED"
        assert guest_post(a, one, endpoint, CONTACT).status_code == 409
        confirmed = guest_post(b, two, allocated.json()["handle"] + "/confirm", CONTACT, "confirm")
        assert confirmed.status_code == 200, confirmed.text
        assert CONTACT["phone"] not in confirmed.text and CONTACT["name"] not in confirmed.text
        assert (
            guest_post(b, two, confirmed.json()["handle"] + "/confirm", CONTACT, "confirm").json()[
                "reference"
            ]
            == confirmed.json()["reference"]
        )
        assert (
            b.get(PUBLIC + "/reservations/session").json()["items"][0]["reference"]
            == confirmed.json()["reference"]
        )
        demo["now"][0] += timedelta(hours=24)
        assert b.get(PUBLIC + "/reservations/" + confirmed.json()["handle"]).status_code == 404
    with demo["factory"]() as db:
        assert db.scalar(select(func.count()).select_from(ReservationContact)) == 1
        assert all(
            CONTACT["phone"] not in item.fingerprint
            for item in db.scalars(select(ReservationReplay))
        )


def test_setup_invalidation_phone_permissions_and_state_boundaries(demo, owner):
    assert publish(owner, demo).status_code == 201
    with (
        TestClient(demo["app"]) as diner,
        TestClient(demo["app"]) as manager,
        TestClient(demo["app"]) as kitchen,
    ):
        login(manager, demo, "manager")
        login(kitchen, demo, "kitchen")
        assert publish(manager, demo, 1).status_code == 403
        assert kitchen.get(demo["base"] + "/reservations", params={"date": DAY}).status_code == 403
        for branch_id in (demo["sibling"], demo["foreign"]):
            assert (
                manager.get(
                    f"/api/v1/branches/{branch_id}/reservations", params={"date": DAY}
                ).status_code
                == 404
            )
        data = availability(diner)
        booked = phone(manager, demo, select_slot(data, "12:00", 2), key="phone")
        assert booked.status_code == 201, booked.text
        assert booked.json()["table"] == "T01"
        assert (
            phone(manager, demo, select_slot(data, "12:00", 2), key="phone").json()["reference"]
            == booked.json()["reference"]
        )
        detail = demo["base"] + "/reservations/" + booked.json()["handle"]
        assert manager.get(detail).json()["contact"]["name"] == CONTACT["name"]
        assert (
            CONTACT["name"]
            not in manager.get(demo["base"] + "/reservations", params={"date": DAY}).text
        )
        headers = guest_headers(diner)
        held = guest_post(diner, headers, "holds", select_slot(data, "18:00")).json()
        closure = demo["base"] + "/hours/exceptions"
        rejected = write(owner, closure, {"local_date": DAY, "closed": True})
        assert rejected.status_code == 409 and booked.json()["reference"] in rejected.text
        assert diner.get(PUBLIC + "/reservations/" + held["handle"]).json()["state"] == "HOLD"
        change = write(
            owner,
            closure,
            {
                "local_date": DAY,
                "closed": False,
                "intervals": [
                    {"opens_at": "12:00", "closes_at": "16:00"},
                ],
            },
        )
        assert change.status_code == 201, change.text
        assert diner.get(PUBLIC + "/reservations/" + held["handle"]).json()["state"] == "CANCELLED"
        assert manager.get(detail).json()["state"] == "CONFIRMED"
        demo["now"][0] = datetime.fromisoformat(booked.json()["starts_at"])
        assert (
            write(
                manager, detail + "/cancel", {"expected_version": 1, "reason": "GUEST_REQUEST"}
            ).status_code
            == 409
        )
        no_show = {"expected_version": 1, "guest_did_not_arrive": True}
        assert write(manager, detail + "/no-show", no_show).status_code == 409
        demo["now"][0] += timedelta(minutes=15)
        assert (
            write(manager, detail + "/no-show", no_show, key="no-show").json()["state"] == "NO_SHOW"
        )
        assert (
            write(manager, detail + "/no-show", no_show, key="no-show").json()["state"] == "NO_SHOW"
        )
        assert (
            write(
                manager, detail + "/cancel", {"expected_version": 2, "reason": "BOOKING_ERROR"}
            ).status_code
            == 409
        )


def test_retention_and_populated_migration(demo, owner):
    config = demo["config"]
    with demo["factory"]() as db:
        before = db.scalar(select(func.count()).select_from(ConfigurationAudit))
    command.downgrade(config, "0002_configuration")
    with demo["factory"]() as db:
        assert db.scalar(select(func.count()).select_from(DiningTable)) == 12
        assert db.scalar(select(func.count()).select_from(ConfigurationAudit)) == before
    command.upgrade(config, "head")
    command.check(config)
    assert publish(owner, demo).status_code == 201
    assert phone(owner, demo, select_slot(availability(owner))).status_code == 201
    with pytest.raises(DBAPIError, match="Downgrade would delete reservation history"):
        command.downgrade(config, "0002_configuration")
    with demo["factory"].begin() as db:
        branch = db.get(Branch, demo["branch"])
        end = db.scalar(select(Allocation.ends_at))
        assert scrub_contacts(db, branch, demo["now"][0]) == 0
        assert scrub_contacts(db, branch, end + timedelta(days=30, microseconds=-1)) == 0
        assert scrub_contacts(db, branch, end + timedelta(days=30)) == 1
        assert scrub_contacts(db, branch, end + timedelta(days=31)) == 0
        assert db.scalar(select(func.count()).select_from(ReservationContact)) == 0
        assert db.scalar(select(func.count()).select_from(Reservation)) == 1
        assert db.scalar(select(func.count()).select_from(ReservationAudit)) == 2


def test_rate_limit_rollover_and_revoked_session(demo, owner, monkeypatch):
    assert publish(owner, demo).status_code == 201
    monkeypatch.setitem(security.LIMITS, "search", 2)
    url = PUBLIC + f"/availability?date={DAY}&party_size=2"
    with TestClient(demo["app"]) as diner:
        headers = guest_headers(diner)
        payload = select_slot(availability(diner, party=2), party=2)
        assert diner.get(url).status_code == 200
        response = diner.get(url)
        assert response.status_code == 429 and int(response.headers["retry-after"]) > 0
        demo["now"][0] += timedelta(minutes=1)
        assert diner.get(url).status_code == 200
        with demo["factory"].begin() as db:
            db.execute(update(GuestSession).values(revoked_at=demo["now"][0]))
        assert guest_post(diner, headers, "holds", payload).status_code == 403


def test_failed_transaction_and_setup_race_restore_state(demo, owner, monkeypatch):
    assert publish(owner, demo).status_code == 201
    fetch = availability(owner)
    target = select_slot(fetch)
    old_audit = service.audit
    with monkeypatch.context() as patch:

        def fail(*args, **kwargs):
            raise RuntimeError("synthetic aborted transaction")

        patch.setattr(service, "audit", fail)
        assert phone(owner, demo, target, key="rollback").status_code == 500
    assert service.audit is old_audit
    with demo["factory"]() as db:
        for table in (Reservation, ReservationReplay, ReservationContact, Allocation):
            assert db.scalar(select(func.count()).select_from(table)) == 0
    with TestClient(demo["app"]) as manager:
        login(manager, demo, "manager")
        barrier = Barrier(2)

        def confirm():
            barrier.wait(timeout=5)
            return phone(owner, demo, target, key="rollback")

        def close():
            barrier.wait(timeout=5)
            return write(
                manager, demo["base"] + "/hours/exceptions", {"local_date": DAY, "closed": True}
            )

        with ThreadPoolExecutor(2) as pool:
            booking, closure = pool.submit(confirm), pool.submit(close)
            results = [booking.result(timeout=20), closure.result(timeout=20)]
        assert sorted(response.status_code for response in results) == [201, 409]
    with demo["factory"]() as db:
        assert db.scalar(select(func.count()).select_from(MutationReplay)) == 2


def test_confirm_waiting_on_branch_lock_expires_at_deadline(demo, owner, monkeypatch):
    assert publish(owner, demo).status_code == 201
    with TestClient(demo["app"]) as diner:
        headers = guest_headers(diner)
        body = select_slot(availability(diner))
        hold = guest_post(diner, headers, "holds", body).json()
        deadline = datetime.fromisoformat(hold["expires_at"])
        demo["now"][0] = deadline - timedelta(microseconds=1)
        waiting = Event()
        original_lock = service.lock_branch

        def signal_then_lock(db, branch):
            waiting.set()
            original_lock(db, branch)

        with ThreadPoolExecutor(1) as pool:
            with demo["factory"].begin() as db:
                branch = db.get(Branch, demo["branch"])
                original_lock(db, branch)
                monkeypatch.setattr(service, "lock_branch", signal_then_lock)
                pending = pool.submit(
                    guest_post,
                    diner,
                    headers,
                    hold["handle"] + "/confirm",
                    CONTACT,
                    "blocked",
                )
                assert waiting.wait(timeout=5)
                demo["now"][0] = deadline
                assert service.expire(db, branch, deadline) == 1
            response = pending.result(timeout=10)
        assert response.status_code == 409
        with demo["factory"]() as db:
            assert db.scalar(select(Reservation.state)) == "EXPIRED"
            assert db.scalar(select(Allocation.released_at)) == deadline
            assert db.scalar(select(func.count()).select_from(ReservationContact)) == 0

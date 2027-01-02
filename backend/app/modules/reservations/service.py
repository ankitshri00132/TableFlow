from collections.abc import Iterator
from contextlib import contextmanager
from datetime import UTC, date, datetime, timedelta
from re import fullmatch
from typing import Any
from uuid import UUID, uuid4
from zoneinfo import ZoneInfo

from fastapi import HTTPException
from pydantic import BaseModel, ValidationError
from sqlalchemy import and_, or_, select, text
from sqlalchemy.exc import DBAPIError
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import Settings
from app.modules.configuration.service import public_branch, scoped
from app.modules.floor.models import DiningArea, DiningTable
from app.modules.organization.models import Branch
from app.modules.reservations import security
from app.modules.reservations.calendar import (
    day_bounds,
    eligible_starts,
    occupied_end,
    service_periods,
)
from app.modules.reservations.models import (
    Allocation,
    BookingPolicy,
    GuestSession,
    Reservation,
    ReservationAudit,
    ReservationContact,
    ReservationReplay,
)
from app.modules.reservations.schemas import (
    Cancellation,
    Contact,
    NoShow,
    Publication,
    Selection,
    Terms,
)


class ReservationError(HTTPException):
    def __init__(self, status: int, code: str, message: str):
        super().__init__(status, message)
        self.code = code


@contextmanager
def transaction(factory: sessionmaker[Session], *, read: bool = False) -> Iterator[Session]:
    try:
        with factory.begin() as db:
            if read:
                db.execute(text("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ READ ONLY"))
            else:
                db.execute(text("SET LOCAL lock_timeout = '3s'"))
            yield db
    except DBAPIError as exc:
        if getattr(exc.orig, "sqlstate", None) in {"55P03", "40001", "40P01"}:
            raise ReservationError(
                503, "reservation_retry", "Please retry the same request."
            ) from None
        if (
            getattr(getattr(exc.orig, "diag", None), "constraint_name", None)
            == "reservation_allocation_no_overlap"
        ):
            raise ReservationError(409, "slot_lost", "That time is no longer available.") from None
        raise


def lock_public_branch(db: Session, slug: str) -> Branch:
    branch = public_branch(db, slug)
    lock_branch(db, branch)
    db.expire(branch)
    return public_branch(db, slug)


def lock_branch(db: Session, branch: Branch) -> None:
    db.execute(
        select(Branch.id)
        .where(
            Branch.id == branch.id,
            Branch.org_id == branch.org_id,
        )
        .with_for_update()
    ).one()


def policy(db: Session, branch: Branch) -> BookingPolicy | None:
    return db.scalar(
        scoped(db, BookingPolicy, branch).order_by(BookingPolicy.version.desc()).limit(1)
    )


def demo_terms(snapshot: dict[str, Any]) -> Terms:
    try:
        terms = Terms.model_validate(snapshot)
    except ValidationError:
        raise HTTPException(404, "This booking policy cannot be used in the local demo.") from None
    if terms.model_dump() != snapshot:
        raise HTTPException(404, "This booking policy cannot be used in the local demo.")
    return terms


def active_policy(db: Session, branch: Branch) -> tuple[BookingPolicy, Terms]:
    current = policy(db, branch)
    if current is None:
        raise ReservationError(
            409, "policy_unpublished", "The owner has not published a booking policy."
        )
    return current, demo_terms(current.terms)


def publish(
    db: Session,
    branch: Branch,
    actor: str,
    payload: Publication,
    key: str,
    now: datetime,
) -> dict[str, Any]:
    # Publication is a configuration command. Its replay carries no contact or credential data.
    from app.core.security import digest
    from app.modules.configuration.models import MutationReplay

    validate_key(key)
    actor_id = UUID(actor)
    action = "reservation-policy:publish"
    fingerprint = digest(payload.model_dump_json())
    previous = db.scalar(
        select(MutationReplay).where(
            MutationReplay.org_id == branch.org_id,
            MutationReplay.branch_id == branch.id,
            MutationReplay.actor_id == actor_id,
            MutationReplay.action == action,
            MutationReplay.key == key,
        )
    )
    if previous:
        if previous.request_hash != fingerprint:
            raise ReservationError(
                409, "idempotency_mismatch", "This request key already has different inputs."
            )
        return previous.result
    current = policy(db, branch)
    version = current.version if current else 0
    if version != payload.expected_version:
        raise ReservationError(
            409, "stale_policy", "The policy changed. Refresh before publishing."
        )
    terms = payload.terms.model_dump()
    result = {"version": version + 1, "terms": terms}
    db.add(
        BookingPolicy(
            org_id=branch.org_id,
            branch_id=branch.id,
            version=version + 1,
            terms=terms,
            published_at=now,
        )
    )
    db.add(
        MutationReplay(
            org_id=branch.org_id,
            branch_id=branch.id,
            actor_id=actor_id,
            action=action,
            key=key,
            request_hash=fingerprint,
            result=result,
        )
    )
    audit(db, branch, actor, "POLICY_PUBLISHED", now)
    return result


def audit(
    db: Session,
    branch: Branch,
    actor: str,
    action: str,
    now: datetime,
    row: Reservation | None = None,
    reason: str | None = None,
) -> None:
    db.add(
        ReservationAudit(
            org_id=branch.org_id,
            branch_id=branch.id,
            actor=actor,
            action=action,
            at=now,
            reservation_id=row.id if row else None,
            reason=reason,
        )
    )


def reservation(
    db: Session, branch: Branch, handle: UUID, guest: GuestSession | None = None
) -> Reservation:
    query = scoped(db, Reservation, branch, handle)
    if guest:
        query = query.where(Reservation.guest_session_id == guest.id)
    row = db.scalar(query)
    if row is None:
        raise HTTPException(404, "Reservation not found.")
    return row


def allocation(db: Session, branch: Branch, row: Reservation) -> Allocation:
    return db.scalars(
        scoped(db, Allocation, branch).where(
            Allocation.reservation_id == row.id,
        )
    ).one()


def summary(row: Reservation, now: datetime, timezone: str) -> dict[str, Any]:
    expired = row.state == "HOLD" and row.expires_at is not None and row.expires_at <= now
    return {
        "handle": row.id,
        "state": "EXPIRED" if expired else row.state,
        "version": row.version,
        "reference": row.reference,
        "starts_at": row.starts_at,
        "expires_at": row.expires_at,
        "server_time": now,
        "timezone": timezone,
        "party_size": row.party_size,
        "terms": row.terms,
        "policy_version": row.policy_version,
    }


def staff_summary(db: Session, branch: Branch, row: Reservation, now: datetime) -> dict[str, Any]:
    table = db.scalars(scoped(db, DiningTable, branch, allocation(db, branch, row).table_id)).one()
    return {**summary(row, now, branch.timezone), "table": table.label, "source": row.source}


def eligible_tables(db: Session, branch: Branch, party: int) -> list[DiningTable]:
    return list(
        db.scalars(
            scoped(db, DiningTable, branch)
            .join(
                DiningArea,
                and_(
                    DiningArea.id == DiningTable.area_id,
                    DiningArea.org_id == DiningTable.org_id,
                    DiningArea.branch_id == DiningTable.branch_id,
                ),
            )
            .where(
                DiningTable.active.is_(True),
                DiningArea.active.is_(True),
                DiningTable.capacity >= party,
            )
            .order_by(
                DiningTable.capacity,
                DiningArea.sort_order,
                DiningTable.normalized_label,
                DiningTable.id,
            )
        )
    )


def allocation_rows(db: Session, branch: Branch) -> Any:
    return (
        select(Allocation, Reservation)
        .join(
            Reservation,
            and_(
                Reservation.id == Allocation.reservation_id,
                Reservation.org_id == Allocation.org_id,
                Reservation.branch_id == Allocation.branch_id,
            ),
        )
        .where(
            Allocation.org_id == branch.org_id,
            Allocation.branch_id == branch.id,
            Allocation.released_at.is_(None),
        )
    )


def blockers(
    db: Session,
    branch: Branch,
    start: datetime,
    end: datetime,
    now: datetime,
) -> list[Allocation]:
    return [
        assigned
        for assigned, _ in db.execute(
            allocation_rows(db, branch).where(
                Allocation.starts_at < end,
                Allocation.ends_at > start,
                or_(Reservation.state != "HOLD", Reservation.expires_at > now),
            )
        )
    ]


def availability(
    db: Session, branch: Branch, day: date, party: int, now: datetime
) -> dict[str, Any]:
    current, terms = active_policy(db, branch)
    weekly, exception, periods = service_periods(db, branch, day)
    zone = ZoneInfo(branch.timezone)
    start, end = day_bounds(branch, day)
    busy = blockers(db, branch, start, end, now)
    tables = eligible_tables(db, branch, party) if 1 <= party <= terms.max_party else []
    slots = []
    for opens, closes in periods:
        for slot in eligible_starts(day, zone, now, terms, [(opens, closes)]):
            slot_end = occupied_end(slot, terms)
            slots.append(
                {
                    "starts_at": slot,
                    "service_start": opens,
                    "service_end": closes,
                    "available": any(
                        not any(
                            a.table_id == table.id and a.starts_at < slot_end and a.ends_at > slot
                            for a in busy
                        )
                        for table in tables
                    ),
                }
            )
    return {
        "server_time": now,
        "timezone": branch.timezone,
        "date": day,
        "policy_version": current.version,
        "schedule_version": weekly,
        "exception_version": exception,
        "terms": terms.model_dump(),
        "oversized": party > terms.max_party,
        "slots": slots,
    }


def close(
    db: Session,
    branch: Branch,
    row: Reservation,
    assigned: Allocation,
    state: str,
    actor: str,
    reason: str,
    now: datetime,
) -> None:
    row.state, row.terminal_at = state, now
    row.version += 1
    assigned.released_at = now
    audit(db, branch, actor, state, now, row, reason)


def expire(
    db: Session,
    branch: Branch,
    now: datetime,
    *,
    limit: int = 100,
    guest_id: UUID | None = None,
    table_ids: list[UUID] | None = None,
    interval: tuple[datetime, datetime] | None = None,
) -> int:
    query = allocation_rows(db, branch).where(
        Reservation.state == "HOLD",
        Reservation.expires_at <= now,
    )
    if guest_id is not None:
        query = query.where(Reservation.guest_session_id == guest_id)
    if table_ids is not None and interval is not None:
        start, end = interval
        query = query.where(
            Allocation.table_id.in_(table_ids),
            Allocation.starts_at < end,
            Allocation.ends_at > start,
        )
    due = list(db.execute(query.order_by(Reservation.expires_at, Reservation.id).limit(limit)))
    for assigned, row in due:
        close(db, branch, row, assigned, "EXPIRED", "system", "HOLD_DEADLINE", now)
    db.flush()
    return len(due)


def validate_key(key: str) -> None:
    if not fullmatch(r"[A-Za-z0-9_.:-]{1,128}", key):
        raise HTTPException(422, "A valid Idempotency-Key is required.")


class Command:
    def __init__(
        self,
        db: Session,
        settings: Settings,
        branch: Branch,
        actor: str,
        action: str,
        key: str,
        payload: BaseModel,
    ):
        validate_key(key)
        self.db, self.branch, self.actor, self.action = db, branch, actor, action
        self.key = security.signature(settings, "command-key", key)
        self.fingerprint = security.signature(settings, "replay", payload.model_dump_json())

    def previous(self) -> Reservation | None:
        branch = self.branch
        saved = self.db.scalar(
            scoped(self.db, ReservationReplay, branch).where(
                ReservationReplay.actor == self.actor,
                ReservationReplay.action == self.action,
                ReservationReplay.key == self.key,
            )
        )
        if saved is None:
            return None
        if saved.fingerprint != self.fingerprint:
            raise ReservationError(
                409, "idempotency_mismatch", "This request key already has different inputs."
            )
        return reservation(self.db, branch, saved.reservation_id)

    def save(self, row: Reservation) -> None:
        self.db.add(
            ReservationReplay(
                org_id=self.branch.org_id,
                branch_id=self.branch.id,
                actor=self.actor,
                action=self.action,
                key=self.key,
                fingerprint=self.fingerprint,
                reservation_id=row.id,
            )
        )


def add_contact(db: Session, branch: Branch, row: Reservation, contact: Contact) -> None:
    db.add(
        ReservationContact(
            org_id=branch.org_id,
            branch_id=branch.id,
            reservation_id=row.id,
            name=contact.name,
            phone=f"+91{contact.phone}",
            notes=contact.notes,
        )
    )


def allocate(
    command: Command,
    selection: Selection,
    now: datetime,
    *,
    guest: GuestSession | None = None,
    contact: Contact | None = None,
) -> Reservation:
    db, branch = command.db, command.branch
    current, terms = active_policy(db, branch)
    previous = command.previous()
    if previous is not None:
        return previous
    zone = ZoneInfo(branch.timezone)
    start = selection.starts_at.astimezone(UTC)
    day = start.astimezone(zone).date()
    weekly, exception, periods = service_periods(db, branch, day)
    if (selection.policy_version, selection.schedule_version, selection.exception_version) != (
        current.version,
        weekly,
        exception,
    ):
        raise ReservationError(
            409, "stale_availability", "Booking terms or hours changed. Search again."
        )
    if start not in eligible_starts(day, zone, now, terms, periods):
        raise ReservationError(
            422, "invalid_slot", "That start is outside the current booking rules."
        )
    if guest:
        expire(db, branch, now, guest_id=guest.id)
        if (
            db.scalar(
                scoped(db, Reservation, branch).where(
                    Reservation.guest_session_id == guest.id,
                    Reservation.state == "HOLD",
                )
            )
            is not None
        ):
            raise ReservationError(
                409, "hold_exists", "Release your current hold before choosing another time."
            )
    end = occupied_end(start, terms)
    tables = eligible_tables(db, branch, selection.party_size)
    expire(db, branch, now, table_ids=[t.id for t in tables], interval=(start, end))
    occupied = {a.table_id for a in blockers(db, branch, start, end, now)}
    # Any due row left after a bounded cleanup batch still blocks at the constraint.
    table = next((t for t in tables if t.id not in occupied), None)
    if table is None:
        raise ReservationError(
            409, "slot_lost", "That time is no longer available. Search again for alternatives."
        )
    row = Reservation(
        id=uuid4(),
        org_id=branch.org_id,
        branch_id=branch.id,
        policy_id=current.id,
        policy_version=current.version,
        terms=terms.model_dump(),
        starts_at=start,
        created_at=now,
        party_size=selection.party_size,
        state="HOLD" if guest else "CONFIRMED",
        source="WEB" if guest else "PHONE",
        guest_session_id=guest.id if guest else None,
        expires_at=now + timedelta(minutes=terms.hold_minutes) if guest else None,
        reference=None if guest else uuid4().hex.upper(),
    )
    db.add(row)
    db.flush()
    db.add(
        Allocation(
            org_id=branch.org_id,
            branch_id=branch.id,
            reservation_id=row.id,
            table_id=table.id,
            starts_at=start,
            ends_at=end,
        )
    )
    if contact:
        add_contact(db, branch, row, contact)
    audit(db, branch, command.actor, row.state, now, row)
    command.save(row)
    return row


def guest_action(
    command: Command,
    row: Reservation,
    now: datetime,
    contact: Contact | None,
) -> Reservation:
    db, branch = command.db, command.branch
    demo_terms(row.terms)
    if contact is not None:
        active_policy(db, branch)
    previous = command.previous()
    if previous is not None:
        return previous
    assigned = allocation(db, branch, row)
    if row.state == "HOLD" and row.expires_at is not None and row.expires_at <= now:
        close(db, branch, row, assigned, "EXPIRED", "system", "HOLD_DEADLINE", now)
        return row
    if row.state != "HOLD" or assigned.released_at is not None:
        raise ReservationError(409, "hold_inactive", "That hold is no longer active.")
    if contact is None:
        close(db, branch, row, assigned, "CANCELLED", command.actor, "GUEST_RELEASE", now)
    else:
        row.state = "CONFIRMED"
        row.reference = uuid4().hex.upper()
        row.version += 1
        add_contact(db, branch, row, contact)
        audit(db, branch, command.actor, "CONFIRMED", now, row)
    command.save(row)
    return row


def staff_action(
    command: Command,
    row: Reservation,
    payload: Cancellation | NoShow,
    now: datetime,
) -> Reservation:
    previous = command.previous()
    if previous is not None:
        return previous
    if row.state != "CONFIRMED" or row.version != payload.expected_version:
        raise ReservationError(
            409, "reservation_conflict", "This reservation changed. Refresh and review it."
        )
    reason: str
    if isinstance(payload, Cancellation):
        if now >= row.starts_at:
            raise ReservationError(
                409, "cancellation_closed", "Staff cancellation closes at the scheduled start."
            )
        state, reason = "CANCELLED", payload.reason
    else:
        grace = timedelta(minutes=demo_terms(row.terms).grace_minutes)
        if now < row.starts_at + grace:
            raise ReservationError(
                409, "grace_active", "The reservation is still in its arrival grace period."
            )
        state, reason = "NO_SHOW", "GUEST_DID_NOT_ARRIVE"
    close(
        command.db,
        command.branch,
        row,
        allocation(command.db, command.branch, row),
        state,
        command.actor,
        reason,
        now,
    )
    command.save(row)
    return row

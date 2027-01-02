from datetime import datetime
from typing import Any
from uuid import UUID, uuid4

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKeyConstraint,
    Index,
    String,
    UniqueConstraint,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB, ExcludeConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.core.db import Base


class BranchRecord:
    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    org_id: Mapped[UUID]
    branch_id: Mapped[UUID]


def branch_fk() -> ForeignKeyConstraint:
    return ForeignKeyConstraint(["org_id", "branch_id"], ["branches.org_id", "branches.id"])


def scoped_fk(column: str, table: str) -> ForeignKeyConstraint:
    return ForeignKeyConstraint(
        ["org_id", "branch_id", column], [f"{table}.org_id", f"{table}.branch_id", f"{table}.id"]
    )


def scoped_id() -> UniqueConstraint:
    return UniqueConstraint("org_id", "branch_id", "id")


class BookingPolicy(BranchRecord, Base):
    __tablename__ = "booking_policies"
    __table_args__ = (
        branch_fk(),
        scoped_id(),
        UniqueConstraint("org_id", "branch_id", "version"),
        CheckConstraint("version > 0 AND jsonb_typeof(terms) = 'object'", name="policy_shape"),
    )
    version: Mapped[int]
    terms: Mapped[dict[str, Any]] = mapped_column(JSONB)
    published_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class GuestSession(BranchRecord, Base):
    __tablename__ = "reservation_guest_sessions"
    __table_args__ = (branch_fk(), scoped_id(), UniqueConstraint("token_hash"))
    token_hash: Mapped[str] = mapped_column(String(64))
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    revoked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class Reservation(BranchRecord, Base):
    __tablename__ = "reservations"
    __table_args__ = (
        branch_fk(),
        scoped_id(),
        scoped_fk("policy_id", "booking_policies"),
        scoped_fk("guest_session_id", "reservation_guest_sessions"),
        UniqueConstraint("org_id", "branch_id", "reference"),
        CheckConstraint("party_size BETWEEN 1 AND 6 AND version > 0", name="reservation_shape"),
        CheckConstraint(
            "(source='WEB' AND guest_session_id IS NOT NULL AND expires_at IS NOT NULL) OR "
            "(source='PHONE' AND guest_session_id IS NULL AND expires_at IS NULL)",
            name="reservation_source",
        ),
        CheckConstraint(
            "state IN ('HOLD','CONFIRMED','EXPIRED','CANCELLED','NO_SHOW') AND "
            "((state IN ('EXPIRED','CANCELLED','NO_SHOW')) = (terminal_at IS NOT NULL)) AND "
            "(state NOT IN ('CONFIRMED','NO_SHOW') OR reference IS NOT NULL) AND "
            "(state NOT IN ('HOLD','EXPIRED') OR reference IS NULL)",
            name="reservation_state",
        ),
        Index("ix_reservation_day", "org_id", "branch_id", "starts_at", "id"),
        Index(
            "ix_reservation_due",
            "org_id",
            "branch_id",
            "expires_at",
            postgresql_where=text("state = 'HOLD'"),
        ),
        Index("ix_reservation_guest", "org_id", "branch_id", "guest_session_id", "created_at"),
        Index(
            "uq_reservation_guest_hold",
            "org_id",
            "branch_id",
            "guest_session_id",
            unique=True,
            postgresql_where=text("state = 'HOLD'"),
        ),
    )
    policy_id: Mapped[UUID]
    policy_version: Mapped[int]
    terms: Mapped[dict[str, Any]] = mapped_column(JSONB)
    guest_session_id: Mapped[UUID | None]
    starts_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    terminal_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    party_size: Mapped[int]
    version: Mapped[int] = mapped_column(default=1)
    source: Mapped[str] = mapped_column(String(8))
    state: Mapped[str] = mapped_column(String(12))
    reference: Mapped[str | None] = mapped_column(String(32))


class ReservationContact(BranchRecord, Base):
    __tablename__ = "reservation_contacts"
    __table_args__ = (
        scoped_fk("reservation_id", "reservations"),
        UniqueConstraint("org_id", "branch_id", "reservation_id"),
    )
    reservation_id: Mapped[UUID]
    name: Mapped[str] = mapped_column(String(80))
    phone: Mapped[str] = mapped_column(String(24))
    notes: Mapped[str] = mapped_column(String(240))


class Allocation(BranchRecord, Base):
    __tablename__ = "reservation_allocations"
    __table_args__ = (
        scoped_fk("reservation_id", "reservations"),
        scoped_fk("table_id", "dining_tables"),
        UniqueConstraint("org_id", "branch_id", "reservation_id"),
        CheckConstraint("starts_at < ends_at", name="reservation_allocation_interval"),
        ExcludeConstraint(
            ("org_id", "="),
            ("branch_id", "="),
            ("table_id", "="),
            (text("tstzrange(starts_at, ends_at, '[)')"), "&&"),
            ops={key: "public.gist_uuid_ops" for key in ("org_id", "branch_id", "table_id")},
            where=text("released_at IS NULL"),
            name="reservation_allocation_no_overlap",
        ),
    )
    reservation_id: Mapped[UUID]
    table_id: Mapped[UUID]
    starts_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    ends_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    released_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class ReservationReplay(BranchRecord, Base):
    __tablename__ = "reservation_replays"
    __table_args__ = (
        branch_fk(),
        scoped_fk("reservation_id", "reservations"),
        UniqueConstraint("org_id", "branch_id", "actor", "action", "key"),
    )
    actor: Mapped[str] = mapped_column(String(48))
    action: Mapped[str] = mapped_column(String(64))
    key: Mapped[str] = mapped_column(String(128))
    fingerprint: Mapped[str] = mapped_column(String(64))
    reservation_id: Mapped[UUID]


class ReservationAudit(BranchRecord, Base):
    __tablename__ = "reservation_audit"
    __table_args__ = (branch_fk(), scoped_fk("reservation_id", "reservations"))
    reservation_id: Mapped[UUID | None]
    actor: Mapped[str] = mapped_column(String(48))
    action: Mapped[str] = mapped_column(String(40))
    reason: Mapped[str | None] = mapped_column(String(40))
    at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class ReservationThrottle(Base):
    __tablename__ = "reservation_throttles"
    bucket: Mapped[str] = mapped_column(String(64), primary_key=True)
    window: Mapped[int]
    count: Mapped[int]

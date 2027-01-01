from datetime import date

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Date,
    ForeignKeyConstraint,
    String,
    UniqueConstraint,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.core.db import Base
from app.core.scoped_models import ScopedRecord


class BranchProfile(ScopedRecord, Base):
    __tablename__ = "branch_profiles"
    __table_args__ = (
        ForeignKeyConstraint(["org_id", "branch_id"], ["branches.org_id", "branches.id"]),
        UniqueConstraint("org_id", "branch_id"),
        CheckConstraint("version > 0", name="profile_version_positive"),
    )
    introduction: Mapped[str] = mapped_column(String(1000), default="")
    cuisine: Mapped[str] = mapped_column(String(100), default="")
    address: Mapped[str] = mapped_column(String(1000), default="")
    phone: Mapped[str] = mapped_column(String(32), default="")


class ServiceSchedule(ScopedRecord, Base):
    """One versioned weekly aggregate, replaced atomically under the branch lock."""

    __tablename__ = "service_schedules"
    __table_args__ = (
        ForeignKeyConstraint(["org_id", "branch_id"], ["branches.org_id", "branches.id"]),
        UniqueConstraint("org_id", "branch_id"),
        CheckConstraint("version > 0", name="schedule_version_positive"),
        CheckConstraint("jsonb_typeof(weekly) = 'array'", name="weekly_array"),
    )
    weekly: Mapped[list[dict[str, object]]] = mapped_column(JSONB, default=list)


class ServiceException(ScopedRecord, Base):
    __tablename__ = "service_date_exceptions"
    __table_args__ = (
        ForeignKeyConstraint(["org_id", "branch_id"], ["branches.org_id", "branches.id"]),
        UniqueConstraint("org_id", "branch_id", "local_date"),
        CheckConstraint("version > 0", name="exception_version_positive"),
        CheckConstraint("jsonb_typeof(intervals) = 'array'", name="exception_intervals_array"),
        CheckConstraint("NOT closed OR intervals = '[]'::jsonb", name="closed_has_no_intervals"),
    )
    local_date: Mapped[date] = mapped_column(Date)
    closed: Mapped[bool] = mapped_column(Boolean)
    active: Mapped[bool] = mapped_column(Boolean, default=True)
    intervals: Mapped[list[dict[str, object]]] = mapped_column(JSONB, default=list)

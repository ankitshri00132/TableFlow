"""Dining setup only. No occupancy, allocation or live table-state workflow."""

from uuid import UUID

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    ForeignKeyConstraint,
    Integer,
    String,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.core.db import Base
from app.core.scoped_models import ScopedRecord


class DiningArea(ScopedRecord, Base):
    __tablename__ = "dining_areas"
    __table_args__ = (
        ForeignKeyConstraint(["org_id", "branch_id"], ["branches.org_id", "branches.id"]),
        UniqueConstraint("org_id", "branch_id", "id"),
        UniqueConstraint("org_id", "branch_id", "normalized_name"),
        CheckConstraint("normalized_name = lower(trim(name))", name="area_name_normalized"),
        CheckConstraint("length(trim(name)) > 0", name="area_name_nonempty"),
        CheckConstraint("sort_order BETWEEN 0 AND 10000", name="area_sort_valid"),
        CheckConstraint("version > 0", name="area_version_positive"),
    )
    name: Mapped[str] = mapped_column(String(100))
    normalized_name: Mapped[str] = mapped_column(String(100))
    sort_order: Mapped[int] = mapped_column(Integer, default=0)
    active: Mapped[bool] = mapped_column(Boolean, default=True)


class DiningTable(ScopedRecord, Base):
    __tablename__ = "dining_tables"
    __table_args__ = (
        UniqueConstraint("org_id", "branch_id", "id", name="uq_dining_table_scope_id"),
        ForeignKeyConstraint(["org_id", "branch_id"], ["branches.org_id", "branches.id"]),
        ForeignKeyConstraint(
            ["org_id", "branch_id", "area_id"],
            ["dining_areas.org_id", "dining_areas.branch_id", "dining_areas.id"],
        ),
        UniqueConstraint("org_id", "branch_id", "normalized_label"),
        CheckConstraint("normalized_label = lower(trim(label))", name="table_label_normalized"),
        CheckConstraint("length(trim(label)) > 0", name="table_label_nonempty"),
        CheckConstraint("capacity BETWEEN 1 AND 20", name="table_capacity_valid"),
        CheckConstraint("version > 0", name="table_version_positive"),
    )
    area_id: Mapped[UUID] = mapped_column(index=True)
    label: Mapped[str] = mapped_column(String(40))
    normalized_label: Mapped[str] = mapped_column(String(40))
    capacity: Mapped[int] = mapped_column(Integer)
    active: Mapped[bool] = mapped_column(Boolean, default=True)

from uuid import UUID

from sqlalchemy import (
    BigInteger,
    Boolean,
    CheckConstraint,
    ForeignKeyConstraint,
    Integer,
    String,
    UniqueConstraint,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.core.db import Base
from app.core.scoped_models import ScopedRecord


class MenuCategory(ScopedRecord, Base):
    __tablename__ = "menu_categories"
    __table_args__ = (
        ForeignKeyConstraint(["org_id", "branch_id"], ["branches.org_id", "branches.id"]),
        UniqueConstraint("org_id", "branch_id", "id"),
        UniqueConstraint("org_id", "branch_id", "normalized_name"),
        CheckConstraint("normalized_name = lower(trim(name))", name="category_name_normalized"),
        CheckConstraint("length(trim(name)) > 0", name="category_name_nonempty"),
        CheckConstraint("sort_order BETWEEN 0 AND 10000", name="category_sort_valid"),
        CheckConstraint("version > 0", name="category_version_positive"),
    )
    name: Mapped[str] = mapped_column(String(100))
    normalized_name: Mapped[str] = mapped_column(String(100))
    sort_order: Mapped[int] = mapped_column(Integer, default=0)
    archived: Mapped[bool] = mapped_column(Boolean, default=False)


class MenuItem(ScopedRecord, Base):
    __tablename__ = "menu_items"
    __table_args__ = (
        ForeignKeyConstraint(["org_id", "branch_id"], ["branches.org_id", "branches.id"]),
        ForeignKeyConstraint(
            ["org_id", "branch_id", "category_id"],
            ["menu_categories.org_id", "menu_categories.branch_id", "menu_categories.id"],
        ),
        UniqueConstraint("org_id", "branch_id", "category_id", "normalized_name"),
        CheckConstraint("normalized_name = lower(trim(name))", name="item_name_normalized"),
        CheckConstraint("length(trim(name)) > 0", name="item_name_nonempty"),
        CheckConstraint("price_paise BETWEEN 1 AND 10000000", name="item_price_valid"),
        CheckConstraint("currency = 'INR'", name="item_currency_inr"),
        CheckConstraint("sort_order BETWEEN 0 AND 10000", name="item_sort_valid"),
        CheckConstraint("version > 0", name="item_version_positive"),
        CheckConstraint("jsonb_typeof(dietary_tags) = 'array'", name="dietary_tags_array"),
        CheckConstraint(
            "image_asset IS NULL OR image_asset IN ('pizza.jpg','noodles.jpg','brownie.jpg')",
            name="item_local_asset_allowlist",
        ),
    )
    category_id: Mapped[UUID] = mapped_column(index=True)
    name: Mapped[str] = mapped_column(String(100))
    normalized_name: Mapped[str] = mapped_column(String(100))
    description: Mapped[str] = mapped_column(String(1000), default="")
    price_paise: Mapped[int] = mapped_column(BigInteger)
    currency: Mapped[str] = mapped_column(String(3), default="INR")
    dietary_tags: Mapped[list[str]] = mapped_column(JSONB, default=list)
    image_asset: Mapped[str | None] = mapped_column(String(40))
    sort_order: Mapped[int] = mapped_column(Integer, default=0)
    available: Mapped[bool] = mapped_column(Boolean, default=True)
    archived: Mapped[bool] = mapped_column(Boolean, default=False)

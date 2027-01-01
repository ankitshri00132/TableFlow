from datetime import date, time
from typing import Annotated, Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

SmallInt = Annotated[int, Field(strict=True, ge=0, le=10000)]
Version = Annotated[int, Field(strict=True, ge=0)]
Name = Annotated[str, Field(min_length=1, max_length=100)]
Asset = Literal["pizza.jpg", "noodles.jpg", "brownie.jpg"]
Tag = Literal["vegetarian", "vegan", "contains-egg"]


class Input(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    @field_validator("*", mode="before")
    @classmethod
    def safe_text(cls, value: object) -> object:
        if isinstance(value, str) and any(ord(c) < 32 for c in value):
            raise ValueError("Control characters are not permitted")
        return value


class AreaInput(Input):
    name: Name
    sort_order: SmallInt = 0
    active: bool = Field(default=True, strict=True)


class AreaPatch(Input):
    expected_version: Version
    name: Name | None = None
    sort_order: SmallInt | None = None
    active: bool | None = Field(default=None, strict=True)


class TableInput(Input):
    area_id: UUID
    label: str = Field(min_length=1, max_length=40)
    capacity: int = Field(strict=True, ge=1, le=20)
    active: bool = Field(default=True, strict=True)


class TablePatch(Input):
    expected_version: Version
    area_id: UUID | None = None
    label: str | None = Field(default=None, min_length=1, max_length=40)
    capacity: int | None = Field(default=None, strict=True, ge=1, le=20)
    active: bool | None = Field(default=None, strict=True)


class CategoryInput(Input):
    name: Name
    sort_order: SmallInt = 0
    archived: bool = Field(default=False, strict=True)


class CategoryPatch(Input):
    expected_version: Version
    name: Name | None = None
    sort_order: SmallInt | None = None
    archived: bool | None = Field(default=None, strict=True)


class ItemInput(Input):
    category_id: UUID
    name: Name
    description: str = Field(default="", max_length=1000)
    price_paise: int = Field(strict=True, ge=1, le=10000000)
    currency: Literal["INR"] = "INR"
    dietary_tags: list[Tag] = Field(default_factory=list, max_length=3)
    image_asset: Asset | None = None
    sort_order: SmallInt = 0
    available: bool = Field(default=True, strict=True)
    archived: bool = Field(default=False, strict=True)

    @field_validator("dietary_tags")
    @classmethod
    def unique_tags(cls, value: list[Tag]) -> list[Tag]:
        if len(value) != len(set(value)) or ("vegan" in value and "contains-egg" in value):
            raise ValueError("Contradictory or duplicate dietary labels")
        return sorted(value)


class ItemPatch(Input):
    expected_version: Version
    category_id: UUID | None = None
    name: Name | None = None
    description: str | None = Field(default=None, max_length=1000)
    price_paise: int | None = Field(default=None, strict=True, ge=1, le=10000000)
    currency: Literal["INR"] | None = None
    dietary_tags: list[Tag] | None = Field(default=None, max_length=3)
    image_asset: Asset | None = None
    sort_order: SmallInt | None = None
    available: bool | None = Field(default=None, strict=True)
    archived: bool | None = Field(default=None, strict=True)


class ProfileInput(Input):
    introduction: str = Field(default="", max_length=1000)
    cuisine: str = Field(default="", max_length=100)
    address: str = Field(default="", max_length=1000)
    phone: str = Field(default="", max_length=32)


class ProfilePatch(Input):
    expected_version: Version
    introduction: str | None = Field(default=None, max_length=1000)
    cuisine: str | None = Field(default=None, max_length=100)
    address: str | None = Field(default=None, max_length=1000)
    phone: str | None = Field(default=None, max_length=32)


class Interval(Input):
    opens_at: time
    closes_at: time

    @model_validator(mode="after")
    def same_day(self) -> Interval:
        if (
            self.opens_at.tzinfo is not None
            or self.closes_at.tzinfo is not None
            or self.opens_at >= self.closes_at
            or self.opens_at.second
            or self.closes_at.second
            or self.opens_at.microsecond
            or self.closes_at.microsecond
        ):
            raise ValueError("Use local minute times, opening before closing; no overnight service")
        return self


class WeeklyInterval(Interval):
    weekday: int = Field(strict=True, ge=0, le=6)


def validate_intervals(intervals: list[Interval]) -> None:
    ordered = sorted(intervals, key=lambda x: x.opens_at)
    if any(a.closes_at > b.opens_at for a, b in zip(ordered, ordered[1:], strict=False)):
        raise ValueError("Service intervals must not overlap")


class HoursInput(Input):
    expected_version: Version
    weekly: list[WeeklyInterval] = Field(max_length=28)

    @field_validator("weekly")
    @classmethod
    def valid_week(cls, value: list[WeeklyInterval]) -> list[WeeklyInterval]:
        for day in range(7):
            validate_intervals([i for i in value if i.weekday == day])
        return sorted(value, key=lambda x: (x.weekday, x.opens_at))


class ExceptionInput(Input):
    local_date: date
    closed: bool = Field(strict=True)
    active: bool = Field(default=True, strict=True)
    intervals: list[Interval] = Field(default_factory=list, max_length=4)

    @model_validator(mode="after")
    def valid_exception(self) -> ExceptionInput:
        if self.closed and self.intervals or not self.closed and not self.intervals:
            raise ValueError("Choose a closure or nonempty replacement hours")
        validate_intervals(self.intervals)
        return self


class ExceptionPatch(Input):
    expected_version: Version
    closed: bool | None = Field(default=None, strict=True)
    active: bool | None = Field(default=None, strict=True)
    intervals: list[Interval] | None = Field(default=None, max_length=4)

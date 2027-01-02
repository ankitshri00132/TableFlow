from re import fullmatch
from typing import Literal

from pydantic import AwareDatetime, BaseModel, ConfigDict, Field, field_validator
from pydantic_core import PydanticCustomError

from app.modules.configuration.schemas import Version


class Input(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


class Terms(Input):
    schema_version: Literal[1] = 1
    mode: Literal["local_no_payment"] = "local_no_payment"
    max_party: Literal[6] = 6
    slot_minutes: Literal[30] = 30
    horizon_days: Literal[30] = 30
    lead_minutes: Literal[30] = 30
    dining_minutes: Literal[90] = 90
    reset_minutes: Literal[15] = 15
    hold_minutes: Literal[10] = 10
    grace_minutes: Literal[15] = 15


class Publication(Input):
    expected_version: Version
    terms: Terms


class Selection(Input):
    starts_at: AwareDatetime
    party_size: int = Field(strict=True, ge=1, le=6)
    policy_version: Version
    schedule_version: Version
    exception_version: Version


class Contact(Input):
    name: str = Field(min_length=1, max_length=80)
    phone: str = Field(description="Exactly 10 ASCII digits. The server adds +91.")
    notes: str = Field(default="", max_length=240)
    acknowledged: Literal[True]

    @field_validator("phone", mode="before")
    @classmethod
    def validate_phone(cls, value: object) -> str:
        # Check the original input before the model can strip whitespace.
        if not isinstance(value, str) or fullmatch(r"[0-9]{10}", value) is None:
            raise PydanticCustomError("reservation_phone_digits", "Invalid reservation phone.")
        return value


class PhoneBooking(Selection):
    contact: Contact


class Cancellation(Input):
    expected_version: Version
    reason: Literal["GUEST_REQUEST", "RESTAURANT_CANCELLATION", "BOOKING_ERROR"]


class NoShow(Input):
    expected_version: Version
    guest_did_not_arrive: Literal[True]


class Release(Input):
    pass

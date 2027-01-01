from datetime import date

import pytest
from pydantic import ValidationError

from app.modules.configuration.schemas import ExceptionInput, HoursInput, ItemInput, TableInput
from app.modules.configuration.service import effective_hours


@pytest.mark.parametrize("amount", [-1, 0, 10.5, True, "100", 10000001])
def test_menu_money_requires_bounded_integer_paise(amount: object) -> None:
    with pytest.raises(ValidationError):
        ItemInput.model_validate(
            {
                "category_id": "00000000-0000-0000-0000-000000000001",
                "name": "Dish",
                "price_paise": amount,
            }
        )


@pytest.mark.parametrize(
    "asset", ["https://example.com/a.jpg", "../private", "/api/v1/me", "pizza.jpg?x=1"]
)
def test_menu_asset_rejects_remote_and_path_input(asset: str) -> None:
    with pytest.raises(ValidationError):
        ItemInput.model_validate(
            {
                "category_id": "00000000-0000-0000-0000-000000000001",
                "name": "Dish",
                "price_paise": 25000,
                "image_asset": asset,
            }
        )


@pytest.mark.parametrize(
    "intervals",
    [
        [{"weekday": 0, "opens_at": "23:00", "closes_at": "01:00"}],
        [{"weekday": 7, "opens_at": "12:00", "closes_at": "16:00"}],
        [
            {"weekday": 0, "opens_at": "12:00", "closes_at": "16:00"},
            {"weekday": 0, "opens_at": "15:00", "closes_at": "17:00"},
        ],
        [{"weekday": 0, "opens_at": "12:00:01", "closes_at": "16:00"}],
    ],
)
def test_invalid_weekly_schedule(intervals: list[dict[str, object]]) -> None:
    with pytest.raises(ValidationError):
        HoursInput.model_validate({"expected_version": 0, "weekly": intervals})


def test_hours_display_precedence_and_adjacent_intervals() -> None:
    weekly = HoursInput.model_validate(
        {
            "expected_version": 0,
            "weekly": [
                {"weekday": 0, "opens_at": "12:00", "closes_at": "14:00"},
                {"weekday": 0, "opens_at": "14:00", "closes_at": "16:00"},
            ],
        }
    ).model_dump(mode="json")["weekly"]
    day = date(2027, 1, 4)
    assert len(effective_hours(weekly, [], day)) == 2
    closure = {"local_date": "2027-01-04", "closed": True, "intervals": []}
    assert effective_hours(weekly, [closure], day) == []
    closure["active"] = False
    assert len(effective_hours(weekly, [closure], day)) == 2
    replacement = {
        "local_date": "2027-01-04",
        "closed": False,
        "intervals": [{"opens_at": "18:00", "closes_at": "20:00"}],
    }
    assert effective_hours(weekly, [replacement], day) == replacement["intervals"]
    assert effective_hours(weekly, [], date(2027, 1, 5)) == []


def test_exception_extra_fields_and_capacity_validation() -> None:
    for data in (
        {
            "local_date": "2027-01-04",
            "closed": True,
            "intervals": [{"opens_at": "12:00", "closes_at": "13:00"}],
        },
        {"local_date": "2027-01-04", "closed": False},
        {"local_date": "2027-01-04", "closed": True, "branch_id": "tamper"},
    ):
        with pytest.raises(ValidationError):
            ExceptionInput.model_validate(data)
    with pytest.raises(ValidationError):
        TableInput.model_validate(
            {"area_id": "00000000-0000-0000-0000-000000000001", "label": "T", "capacity": True}
        )

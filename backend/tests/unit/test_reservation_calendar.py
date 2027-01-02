from datetime import UTC, date, datetime, timedelta
from zoneinfo import ZoneInfo

from app.modules.reservations.calendar import eligible_starts, occupied_end
from app.modules.reservations.schemas import Terms

NOIDA = ZoneInfo("Asia/Kolkata")


def test_slot_grid_lead_reset_close_and_local_date() -> None:
    now = datetime(2027, 2, 1, 6, tzinfo=UTC)
    day = now.astimezone(NOIDA).date()
    start = datetime(2027, 2, 1, 12, tzinfo=NOIDA)
    close = datetime(2027, 2, 1, 13, 45, tzinfo=NOIDA)
    terms = Terms()
    assert occupied_end(start, terms) == close
    assert eligible_starts(day, NOIDA, now, terms, [(start, close)]) == [start]
    assert not eligible_starts(day, NOIDA, now + timedelta(microseconds=1), terms, [(start, close)])
    assert not eligible_starts(day, NOIDA, now, terms, [(start, close - timedelta(minutes=1))])
    midnight = datetime(2027, 2, 1, 18, 30, tzinfo=UTC)
    assert not eligible_starts(date(2027, 2, 1), NOIDA, midnight, terms, [(start, close)])

from datetime import date, datetime, time, timedelta
from typing import Any, cast
from zoneinfo import ZoneInfo

from sqlalchemy.orm import Session

from app.modules.configuration.service import effective_hours, scoped
from app.modules.organization.configuration_models import ServiceException, ServiceSchedule
from app.modules.organization.models import Branch
from app.modules.reservations.schemas import Terms


def service_periods(
    db: Session, branch: Branch, day: date
) -> tuple[int, int, list[tuple[datetime, datetime]]]:
    schedule = db.scalar(scoped(db, ServiceSchedule, branch))
    exception = db.scalar(
        scoped(db, ServiceException, branch).where(ServiceException.local_date == day)
    )
    weekly = cast(list[dict[str, Any]], schedule.weekly) if schedule else []
    overrides = (
        [
            {
                "local_date": day.isoformat(),
                "active": exception.active,
                "closed": exception.closed,
                "intervals": exception.intervals,
            }
        ]
        if exception
        else []
    )
    zone = ZoneInfo(branch.timezone)
    periods = effective_hours(weekly, overrides, day)
    return (
        schedule.version if schedule else 0,
        exception.version if exception else 0,
        sorted(
            (
                datetime.combine(day, time.fromisoformat(p["opens_at"]), zone),
                datetime.combine(day, time.fromisoformat(p["closes_at"]), zone),
            )
            for p in periods
        ),
    )


def day_bounds(branch: Branch, day: date) -> tuple[datetime, datetime]:
    zone = ZoneInfo(branch.timezone)
    start = datetime.combine(day, time.min, zone)
    return start, start + timedelta(days=1)


def occupied_end(start: datetime, terms: Terms) -> datetime:
    return start + timedelta(minutes=terms.dining_minutes + terms.reset_minutes)


def eligible_starts(
    day: date,
    zone: ZoneInfo,
    now: datetime,
    terms: Terms,
    periods: list[tuple[datetime, datetime]],
) -> list[datetime]:
    today = now.astimezone(zone).date()
    if not today <= day <= today + timedelta(days=terms.horizon_days):
        return []
    earliest = now + timedelta(minutes=terms.lead_minutes)
    step = timedelta(minutes=terms.slot_minutes)
    starts: list[datetime] = []
    for opens, closes in periods:
        start = opens
        while occupied_end(start, terms) <= closes:
            if start >= earliest:
                starts.append(start)
            start += step
    return starts

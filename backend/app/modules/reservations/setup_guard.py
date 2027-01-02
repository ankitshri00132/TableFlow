from datetime import date, datetime
from uuid import UUID
from zoneinfo import ZoneInfo

from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.modules.configuration.service import scoped
from app.modules.floor.models import DiningArea, DiningTable
from app.modules.organization.models import Branch
from app.modules.reservations.calendar import day_bounds, service_periods
from app.modules.reservations.models import Allocation, Reservation
from app.modules.reservations.service import allocation_rows, close


def guard_setup(
    db: Session,
    branch: Branch,
    actor: UUID,
    kind: str,
    now: datetime,
    changed: DiningTable | DiningArea | None = None,
    *,
    day: date | None = None,
) -> None:
    query = allocation_rows(db, branch).where(Allocation.ends_at > now)
    if isinstance(changed, DiningTable):
        query = query.where(Allocation.table_id == changed.id)
    elif isinstance(changed, DiningArea):
        tables = scoped(db, DiningTable, branch).where(DiningTable.area_id == changed.id)
        query = query.where(Allocation.table_id.in_(tables.with_only_columns(DiningTable.id)))
    if day is not None:
        start, end = day_bounds(branch, day)
        query = query.where(Allocation.starts_at >= start, Allocation.starts_at < end)
    conflicts: list[str] = []
    invalid_holds: list[tuple[Allocation, Reservation]] = []
    zone = ZoneInfo(branch.timezone)
    for assigned, row in db.execute(query.order_by(Reservation.starts_at, Reservation.id)):
        if row.state == "HOLD" and row.expires_at is not None and row.expires_at <= now:
            continue
        if isinstance(changed, DiningTable):
            invalid = not changed.active or changed.capacity < row.party_size
        elif isinstance(changed, DiningArea):
            invalid = not changed.active
        else:
            _, _, periods = service_periods(db, branch, row.starts_at.astimezone(zone).date())
            invalid = not any(
                opens <= assigned.starts_at and assigned.ends_at <= closes
                for opens, closes in periods
            )
        if not invalid:
            continue
        if row.state == "CONFIRMED" and row.reference:
            conflicts.append(row.reference)
        elif row.state == "HOLD":
            invalid_holds.append((assigned, row))
    if conflicts:
        refs = ", ".join(conflicts[:5])
        raise HTTPException(
            409, f"Change affects {len(conflicts)} confirmed reservation(s). References: {refs}."
        )
    for assigned, row in invalid_holds:
        close(
            db, branch, row, assigned, "CANCELLED", f"staff:{actor}", f"SETUP_{kind.upper()}", now
        )

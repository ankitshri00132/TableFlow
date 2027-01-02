"""Transactional configuration commands. Lock order: staff session, branch, resource.

The branch lock deliberately serializes this small configuration workload, including
parent-state checks, size limits, replay claims and writes. No network calls here.
"""

import json
import re
from datetime import date, timedelta
from typing import Any, cast
from uuid import UUID
from zoneinfo import ZoneInfo

from fastapi import HTTPException
from pydantic import BaseModel, ValidationError
from sqlalchemy import Select, func, inspect, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, sessionmaker

from app.core.security import digest, utcnow
from app.modules.catalog.models import MenuCategory, MenuItem
from app.modules.configuration.models import ConfigurationAudit, MutationReplay
from app.modules.configuration.schemas import (
    AreaInput,
    CategoryInput,
    ExceptionInput,
    HoursInput,
    ItemInput,
    ProfileInput,
    TableInput,
)
from app.modules.floor.models import DiningArea, DiningTable
from app.modules.identity.models import BranchGrant, Membership, User
from app.modules.identity.service import find_session, require_csrf
from app.modules.organization.configuration_models import (
    BranchProfile,
    ServiceException,
    ServiceSchedule,
)
from app.modules.organization.constants import BRANCH_ID
from app.modules.organization.models import Branch, Organization

MODELS: dict[str, type[Any]] = {
    "areas": DiningArea,
    "tables": DiningTable,
    "menu/categories": MenuCategory,
    "menu/items": MenuItem,
    "settings": BranchProfile,
    "hours/exceptions": ServiceException,
    "hours": ServiceSchedule,
}
INPUTS: dict[str, type[BaseModel]] = {
    "areas": AreaInput,
    "tables": TableInput,
    "menu/categories": CategoryInput,
    "menu/items": ItemInput,
    "settings": ProfileInput,
    "hours/exceptions": ExceptionInput,
}


def conflict(message: str) -> None:
    raise HTTPException(409, message)


def authorize(
    db: Session, cookie: str, branch_id: UUID, *, csrf: str | None = None, owner: bool = False
) -> tuple[Branch, UUID]:
    session = require_csrf(db, cookie, csrf) if csrf is not None else find_session(db, cookie)
    if session is None or session.user_id is None:
        raise HTTPException(401, "Please sign in.")
    user = db.get(User, session.user_id)
    if user is None or not user.active:
        raise HTTPException(401, "Please sign in.")
    # Lock the branch for writes before the authoritative scope/role check.
    if csrf is not None:
        db.scalar(select(Branch).where(Branch.id == branch_id).with_for_update())
        if find_session(db, cookie) is None:
            raise HTTPException(401, "Please sign in.")
    result = db.execute(
        select(Branch, Membership.role)
        .join(Organization, Organization.id == Branch.org_id)
        .join(
            BranchGrant,
            (BranchGrant.org_id == Branch.org_id) & (BranchGrant.branch_id == Branch.id),
        )
        .join(
            Membership,
            (Membership.org_id == BranchGrant.org_id)
            & (Membership.id == BranchGrant.membership_id),
        )
        .join(User, User.id == Membership.user_id)
        .where(
            Branch.id == branch_id,
            Branch.active.is_(True),
            Organization.active.is_(True),
            Membership.user_id == user.id,
            Membership.active.is_(True),
            User.active.is_(True),
        )
    ).one_or_none()
    if result is None:
        raise HTTPException(404, "Branch not found.")
    branch, role = result
    if role not in ({"owner"} if owner else {"owner", "manager"}):
        raise HTTPException(403, "Your role cannot perform this configuration action.")
    return branch, user.id


def scoped[T](
    db: Session, model: type[T], branch: Branch, object_id: UUID | None = None
) -> Select[T]:
    columns = cast(Any, model).__table__.c
    query = select(model).where(columns.org_id == branch.org_id, columns.branch_id == branch.id)
    if object_id is not None:
        query = query.where(columns.id == object_id)
    return query


def resource(db: Session, model: type[Any], branch: Branch, object_id: UUID) -> Any:
    row = db.scalar(scoped(db, model, branch, object_id))
    if row is None:
        raise HTTPException(404, "Configuration record not found.")
    return row


def dto(row: Any) -> dict[str, Any]:
    """Explicit internal fields; normalize dates/UUIDs through JSON, never ORM dumping."""
    result: dict[str, Any] = {}
    for column in inspect(type(row)).columns:
        if column.key not in {"org_id", "branch_id", "normalized_name", "normalized_label"}:
            result[column.key] = getattr(row, column.key)
    return json.loads(json.dumps(result, default=str))  # type: ignore[no-any-return]


def list_records(
    factory: sessionmaker[Session],
    cookie: str,
    branch_id: UUID,
    kind: str,
    limit: int = 50,
    offset: int = 0,
) -> dict[str, Any]:
    with factory() as db:
        branch, _ = authorize(db, cookie, branch_id)
        model = MODELS[kind]
        query = scoped(db, model, branch)
        order = getattr(model, "sort_order", model.created_at)
        return {
            "items": [
                dto(r)
                for r in db.scalars(query.order_by(order, model.id).limit(limit).offset(offset))
            ]
        }


def settings(factory: sessionmaker[Session], cookie: str, branch_id: UUID) -> dict[str, Any]:
    with factory() as db:
        branch, _ = authorize(db, cookie, branch_id)
        profile = db.scalar(scoped(db, BranchProfile, branch))
        return {
            "name": branch.name,
            "timezone": branch.timezone,
            "slug": branch.slug,
            "profile": dto(profile) if profile else {"version": 0, **ProfileInput().model_dump()},
        }


def hours(factory: sessionmaker[Session], cookie: str, branch_id: UUID) -> dict[str, Any]:
    with factory() as db:
        branch, _ = authorize(db, cookie, branch_id)
        row = db.scalar(scoped(db, ServiceSchedule, branch))
        exceptions = db.scalars(
            scoped(db, ServiceException, branch).order_by(ServiceException.local_date)
        ).all()
        return {
            "version": row.version if row else 0,
            "weekly": row.weekly if row else [],
            "exceptions": [dto(e) for e in exceptions],
        }


def check_parent(db: Session, branch: Branch, kind: str, values: dict[str, Any], row: Any) -> None:
    if kind == "tables":
        area = resource(db, DiningArea, branch, values["area_id"])
        if values["active"] and not area.active:
            conflict("Activate the area before activating a table.")
    elif kind == "areas" and not values["active"] and row is not None:
        if db.scalar(
            scoped(db, DiningTable, branch)
            .where(DiningTable.area_id == row.id, DiningTable.active.is_(True))
            .limit(1)
        ):
            conflict("Deactivate or move active tables before deactivating this area.")
    elif kind == "menu/items":
        category = resource(db, MenuCategory, branch, values["category_id"])
        if not values["archived"] and category.archived:
            conflict("Restore the category before restoring or creating its item.")
    elif kind == "menu/categories" and values["archived"] and row is not None:
        if db.scalar(
            scoped(db, MenuItem, branch)
            .where(MenuItem.category_id == row.id, MenuItem.archived.is_(False))
            .limit(1)
        ):
            conflict("Archive or move all items before archiving this category.")


def mutate(
    factory: sessionmaker[Session],
    cookie: str,
    csrf: str,
    branch_id: UUID,
    kind: str,
    payload: BaseModel,
    key: str,
    correlation_id: str,
    object_id: UUID | None = None,
    *,
    update: bool = False,
) -> dict[str, Any]:
    if not re.fullmatch(r"[A-Za-z0-9_.:-]{1,128}", key):
        raise HTTPException(422, "A valid Idempotency-Key is required.")
    action = f"{kind}:{object_id or 'aggregate'}:{'update' if update else 'create'}"
    request_hash = digest(
        json.dumps(
            payload.model_dump(mode="json", exclude_unset=True),
            sort_keys=True,
            separators=(",", ":"),
        )
    )
    try:
        with factory.begin() as db:
            branch, actor_id = authorize(db, cookie, branch_id, csrf=csrf, owner=kind == "settings")
            model = MODELS[kind]
            # Nested inaccessible IDs resolve to 404 even on replay.
            row = resource(db, model, branch, object_id) if object_id else None
            replay = db.scalar(
                select(MutationReplay).where(
                    MutationReplay.org_id == branch.org_id,
                    MutationReplay.branch_id == branch.id,
                    MutationReplay.actor_id == actor_id,
                    MutationReplay.action == action,
                    MutationReplay.key == key,
                )
            )
            if replay:
                if replay.request_hash != request_hash:
                    conflict("Idempotency key was already used with different inputs.")
                return replay.result
            if kind in {"settings", "hours"}:
                row = db.scalar(scoped(db, model, branch))
            before = dto(row) if row else None
            submitted = payload.model_dump(exclude_unset=True)
            expected = submitted.pop("expected_version", None)
            if update and expected != (row.version if row else 0):
                conflict("This record changed. Refresh and review your edits before saving again.")
            if kind == "hours":
                validated = HoursInput.model_validate(payload.model_dump())
                values = {"weekly": validated.model_dump(mode="json")["weekly"]}
            else:
                input_type = INPUTS[kind]
                existing = {k: getattr(row, k) for k in input_type.model_fields} if row else {}
                values = input_type.model_validate({**existing, **submitted}).model_dump()
                check_parent(db, branch, kind, values, row)
            if row is None:
                if kind in {"menu/items", "menu/categories"}:
                    count = (
                        db.scalar(
                            select(func.count())
                            .select_from(model)
                            .where(model.org_id == branch.org_id, model.branch_id == branch.id)
                        )
                        or 0
                    )
                    if count >= (500 if kind == "menu/items" else 50):
                        conflict("This demo's menu size limit has been reached.")
                row = model(org_id=branch.org_id, branch_id=branch.id, **values)
                db.add(row)
            else:
                for field, value in values.items():
                    setattr(row, field, value)
                row.version += 1
            if "name" in values:
                row.normalized_name = values["name"].lower()
            if "label" in values:
                row.normalized_label = values["label"].lower()
            if kind == "hours/exceptions":
                row.intervals = ExceptionInput.model_validate(values).model_dump(mode="json")[
                    "intervals"
                ]
            db.flush()
            if kind in {"hours", "hours/exceptions"} or (update and kind in {"tables", "areas"}):
                from app.modules.reservations.setup_guard import guard_setup

                guard_setup(
                    db,
                    branch,
                    actor_id,
                    kind,
                    utcnow(),
                    changed=row if kind in {"tables", "areas"} else None,
                    day=row.local_date if kind == "hours/exceptions" else None,
                )
            result = dto(row)
            db.add(
                ConfigurationAudit(
                    org_id=branch.org_id,
                    branch_id=branch.id,
                    actor_id=actor_id,
                    action=action,
                    object_id=row.id,
                    before=before,
                    after=result,
                    correlation_id=correlation_id,
                )
            )
            db.add(
                MutationReplay(
                    org_id=branch.org_id,
                    branch_id=branch.id,
                    actor_id=actor_id,
                    action=action,
                    key=key,
                    request_hash=request_hash,
                    result=result,
                )
            )
            return result
    except ValidationError:
        raise HTTPException(422, "Check the submitted configuration fields.") from None
    except IntegrityError:
        raise HTTPException(
            409, "A name, label or date already exists, or a reference is invalid."
        ) from None


def public_branch(db: Session, slug: str) -> Branch:
    branch = db.scalar(
        select(Branch)
        .join(Organization)
        .where(
            Branch.id == BRANCH_ID,
            Branch.slug == slug,
            Branch.active.is_(True),
            Organization.active.is_(True),
        )
    )
    if branch is None:
        raise HTTPException(404, "Location not found.")
    return branch


def public_details(factory: sessionmaker[Session], slug: str) -> dict[str, Any]:
    with factory() as db:
        branch = public_branch(db, slug)
        profile = db.scalar(scoped(db, BranchProfile, branch))
        schedule = db.scalar(scoped(db, ServiceSchedule, branch))
        today = utcnow().astimezone(ZoneInfo(branch.timezone)).date()
        exceptions = db.scalars(
            scoped(db, ServiceException, branch)
            .where(
                ServiceException.active.is_(True),
                ServiceException.local_date >= today,
                ServiceException.local_date <= today + timedelta(days=365),
            )
            .order_by(ServiceException.local_date)
        ).all()
        return {
            "name": branch.name,
            "slug": branch.slug,
            "timezone": branch.timezone,
            **(
                {k: getattr(profile, k) for k in ProfileInput.model_fields}
                if profile
                else ProfileInput().model_dump()
            ),
            "hours_configured": schedule is not None,
            "weekly": schedule.weekly if schedule else [],
            "exceptions": [
                {
                    "local_date": e.local_date.isoformat(),
                    "closed": e.closed,
                    "intervals": e.intervals,
                }
                for e in exceptions
            ],
        }


def public_menu(factory: sessionmaker[Session], slug: str) -> dict[str, Any]:
    with factory() as db:
        branch = public_branch(db, slug)
        categories = db.scalars(
            scoped(db, MenuCategory, branch)
            .where(MenuCategory.archived.is_(False))
            .order_by(MenuCategory.sort_order, MenuCategory.id)
        ).all()
        items = db.scalars(
            scoped(db, MenuItem, branch)
            .where(MenuItem.archived.is_(False))
            .order_by(MenuItem.sort_order, MenuItem.id)
        ).all()
        fields = (
            "id",
            "category_id",
            "name",
            "description",
            "price_paise",
            "currency",
            "dietary_tags",
            "image_asset",
            "available",
        )
        return {
            "categories": [
                {
                    "id": str(c.id),
                    "name": c.name,
                    "items": [
                        {
                            k: str(getattr(i, k)) if k in {"id", "category_id"} else getattr(i, k)
                            for k in fields
                        }
                        for i in items
                        if i.category_id == c.id
                    ],
                }
                for c in categories
            ]
        }


def effective_hours(
    weekly: list[dict[str, Any]], exceptions: list[dict[str, Any]], day: date
) -> list[dict[str, Any]]:
    """Display-only local calendar helper; no reservation/closing-time allocation rule."""
    override = next(
        (e for e in exceptions if e["local_date"] == day.isoformat() and e.get("active", True)),
        None,
    )
    if override:
        return [] if override["closed"] else override["intervals"]
    return [
        {k: v for k, v in i.items() if k != "weekday"}
        for i in weekly
        if i["weekday"] == day.weekday()
    ]

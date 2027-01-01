"""Approved fictional configuration fixture; explicit local action, never a migration."""

import json
from pathlib import Path
from typing import Any, cast
from uuid import UUID, uuid5

from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.orm import Session, sessionmaker

from app.modules.catalog.models import MenuCategory, MenuItem
from app.modules.configuration.models import ConfigurationAudit
from app.modules.configuration.schemas import (
    AreaInput,
    CategoryInput,
    HoursInput,
    ItemInput,
    ProfileInput,
    TableInput,
)
from app.modules.configuration.service import check_parent, dto
from app.modules.floor.models import DiningArea, DiningTable
from app.modules.identity.models import BranchGrant, Membership, User
from app.modules.organization.configuration_models import BranchProfile, ServiceSchedule
from app.modules.organization.constants import BRANCH_ID, ORG_ID
from app.modules.organization.models import Branch

MANIFEST = Path(__file__).with_name("seed_manifest.json")


def seed_configuration(factory: sessionmaker[Session], *, environment: str) -> None:
    if environment not in {"development", "test"}:
        raise ValueError("Configuration fixtures are permitted only in development/test.")
    data = json.loads(MANIFEST.read_text(encoding="utf-8"))
    with factory.begin() as db:
        branch = db.scalar(
            select(Branch).where(Branch.id == BRANCH_ID, Branch.org_id == ORG_ID).with_for_update()
        )
        if branch is None or not branch.active:
            raise ValueError("Provision the existing local fictional identity first.")
        actor = db.scalar(
            select(User.id)
            .join(Membership, Membership.user_id == User.id)
            .join(
                BranchGrant,
                (BranchGrant.membership_id == Membership.id)
                & (BranchGrant.org_id == Membership.org_id),
            )
            .where(
                User.active.is_(True),
                Membership.active.is_(True),
                Membership.role == "owner",
                Membership.org_id == ORG_ID,
                BranchGrant.branch_id == BRANCH_ID,
            )
        )
        if actor is None:
            raise ValueError("An explicitly granted active owner is required for fixture audit.")

        def insert(
            kind: str,
            model: type[Any],
            validator: type[BaseModel],
            name: str,
            values: dict[str, Any],
        ) -> UUID:
            object_id = uuid5(BRANCH_ID, f"m2:{kind}:{name}")
            existing = db.get(model, object_id)
            if existing is not None:
                if existing.org_id != ORG_ID or existing.branch_id != BRANCH_ID:
                    raise ValueError("Fixture identity belongs to another scope.")
                return object_id
            # Pre-existing aggregate setup must never be overwritten or duplicated.
            if kind in {"settings", "hours"}:
                aggregate = db.scalar(
                    select(model).where(model.org_id == ORG_ID, model.branch_id == BRANCH_ID)
                )
                if aggregate is not None:
                    return cast(UUID, aggregate.id)
            fields = validator.model_validate(values).model_dump()
            fields.pop("expected_version", None)
            check_parent(db, branch, kind, fields, None)
            if kind == "hours":
                fields = {
                    "weekly": validator.model_validate(values).model_dump(mode="json")["weekly"]
                }
            if "name" in fields:
                fields["normalized_name"] = fields["name"].lower()
            if "label" in fields:
                fields["normalized_label"] = fields["label"].lower()
            row = model(id=object_id, org_id=ORG_ID, branch_id=BRANCH_ID, **fields)
            db.add(row)
            db.flush()
            db.add(
                ConfigurationAudit(
                    org_id=ORG_ID,
                    branch_id=BRANCH_ID,
                    actor_id=actor,
                    action=f"seed:{kind}",
                    object_id=object_id,
                    before=None,
                    after=dto(row),
                    correlation_id=str(uuid5(object_id, "seed-audit")),
                )
            )
            return object_id

        insert("settings", BranchProfile, ProfileInput, "profile", data["profile"])
        insert(
            "hours",
            ServiceSchedule,
            HoursInput,
            "weekly",
            {"expected_version": 0, "weekly": data["weekly"]},
        )
        areas = {
            a["name"]: insert("areas", DiningArea, AreaInput, a["name"], a) for a in data["areas"]
        }
        for table in data["tables"]:
            values = {k: v for k, v in table.items() if k != "area"}
            values["area_id"] = areas[table["area"]]
            insert("tables", DiningTable, TableInput, table["label"], values)
        categories = {
            c["name"]: insert("menu/categories", MenuCategory, CategoryInput, c["name"], c)
            for c in data["categories"]
        }
        for item in data["items"]:
            values = {k: v for k, v in item.items() if k != "category"}
            values["category_id"] = categories[item["category"]]
            insert("menu/items", MenuItem, ItemInput, item["name"], values)

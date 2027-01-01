from typing import Any
from uuid import UUID

from fastapi import APIRouter, HTTPException, Query, Request
from pydantic import BaseModel

from app.modules.configuration import service
from app.modules.configuration.schemas import (
    AreaInput,
    AreaPatch,
    CategoryInput,
    CategoryPatch,
    ExceptionInput,
    ExceptionPatch,
    HoursInput,
    ItemInput,
    ItemPatch,
    ProfilePatch,
    TableInput,
    TablePatch,
)
from app.modules.identity.routes import COOKIE, mutation_credentials

router = APIRouter(prefix="/api/v1")


def save(
    request: Request,
    branch_id: UUID,
    kind: str,
    payload: BaseModel,
    object_id: UUID | None = None,
    *,
    update: bool = False,
) -> dict[str, Any]:
    cookie, csrf = mutation_credentials(request)
    return service.mutate(
        request.app.state.db,
        cookie,
        csrf,
        branch_id,
        kind,
        payload,
        request.headers.get("idempotency-key", ""),
        request.state.correlation_id,
        object_id,
        update=update,
    )


@router.get("/public/branches")
def public_branches(request: Request) -> dict[str, Any]:
    try:
        branch = service.public_details(request.app.state.db, "juniper-table")
    except HTTPException as exc:
        if exc.status_code == 404:
            return {"items": []}
        raise
    return {"items": [{k: branch[k] for k in ("name", "slug", "timezone", "address")}]}


@router.get("/public/branches/{slug}")
def public_details(slug: str, request: Request) -> dict[str, Any]:
    return service.public_details(request.app.state.db, slug)


@router.get("/public/branches/{slug}/menu")
def public_menu(slug: str, request: Request) -> dict[str, Any]:
    return service.public_menu(request.app.state.db, slug)


@router.get("/branches/{branch_id}/settings")
def settings(branch_id: UUID, request: Request) -> dict[str, Any]:
    return service.settings(request.app.state.db, request.cookies.get(COOKIE, ""), branch_id)


@router.patch("/branches/{branch_id}/settings")
def update_settings(branch_id: UUID, payload: ProfilePatch, request: Request) -> dict[str, Any]:
    return save(request, branch_id, "settings", payload, update=True)


@router.get("/branches/{branch_id}/hours")
def hours(branch_id: UUID, request: Request) -> dict[str, Any]:
    return service.hours(request.app.state.db, request.cookies.get(COOKIE, ""), branch_id)


@router.patch("/branches/{branch_id}/hours")
def update_hours(branch_id: UUID, payload: HoursInput, request: Request) -> dict[str, Any]:
    return save(request, branch_id, "hours", payload, update=True)


def register_resource(kind: str, create_type: type[BaseModel], patch_type: type[BaseModel]) -> None:
    """Register identical REST shapes with concrete Pydantic OpenAPI body schemas."""
    path = "/branches/{branch_id}/" + kind

    def listing(
        branch_id: UUID,
        request: Request,
        limit: int = Query(50, ge=1, le=100),
        offset: int = Query(0, ge=0),
    ) -> dict[str, Any]:
        return service.list_records(
            request.app.state.db, request.cookies.get(COOKIE, ""), branch_id, kind, limit, offset
        )

    def create(branch_id: UUID, payload: BaseModel, request: Request) -> dict[str, Any]:
        return save(request, branch_id, kind, payload)

    def update(
        branch_id: UUID, object_id: UUID, payload: BaseModel, request: Request
    ) -> dict[str, Any]:
        return save(request, branch_id, kind, payload, object_id, update=True)

    def detail(branch_id: UUID, object_id: UUID, request: Request) -> dict[str, Any]:
        with request.app.state.db() as db:
            branch, _ = service.authorize(db, request.cookies.get(COOKIE, ""), branch_id)
            return service.dto(service.resource(db, service.MODELS[kind], branch, object_id))

    create.__annotations__["payload"] = create_type
    update.__annotations__["payload"] = patch_type
    name = kind.replace("/", "_")
    router.add_api_route(path, listing, methods=["GET"], name=f"list_{name}")
    router.add_api_route(path, create, methods=["POST"], status_code=201, name=f"create_{name}")
    router.add_api_route(path + "/{object_id}", detail, methods=["GET"], name=f"get_{name}")
    router.add_api_route(path + "/{object_id}", update, methods=["PATCH"], name=f"update_{name}")


register_resource("areas", AreaInput, AreaPatch)
register_resource("tables", TableInput, TablePatch)
register_resource("menu/categories", CategoryInput, CategoryPatch)
register_resource("menu/items", ItemInput, ItemPatch)
register_resource("hours/exceptions", ExceptionInput, ExceptionPatch)

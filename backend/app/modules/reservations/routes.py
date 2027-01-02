from datetime import date
from typing import Annotated, Any
from uuid import UUID

from fastapi import APIRouter, HTTPException, Query, Request, Response

from app.core.errors import error_response
from app.core.security import utcnow
from app.modules.configuration.service import authorize, public_branch, scoped
from app.modules.identity.routes import COOKIE as STAFF_COOKIE
from app.modules.identity.routes import mutation_credentials
from app.modules.reservations import security, service
from app.modules.reservations.calendar import day_bounds
from app.modules.reservations.models import Reservation, ReservationContact
from app.modules.reservations.schemas import (
    Cancellation,
    Contact,
    NoShow,
    PhoneBooking,
    Publication,
    Release,
    Selection,
    Terms,
)

router = APIRouter(prefix="/api/v1")
PUBLIC = "/public/branches/{slug}"
STAFF = "/branches/{branch_id}"
Party = Annotated[int, Query(ge=1, le=100)]


def key(request: Request) -> str:
    return request.headers.get("idempotency-key", "")


def guest_rate(request: Request, action: str) -> None:
    security.local_demo(request.app.state.settings)
    security.throttle(request.app.state.db, request, action)


@router.get(PUBLIC + "/availability")
def availability(slug: str, date: date, party_size: Party, request: Request) -> dict[str, Any]:
    guest_rate(request, "search")
    with service.transaction(request.app.state.db, read=True) as db:
        branch = public_branch(db, slug)
        return service.availability(db, branch, date, party_size, utcnow())


@router.get(PUBLIC + "/reservations/session")
def guest_session(slug: str, request: Request, response: Response) -> dict[str, Any]:
    settings = request.app.state.settings
    if request.headers.get("origin") not in {None, settings.app_origin} or (
        request.headers.get("sec-fetch-site") == "cross-site"
    ):
        raise HTTPException(403, "Cross-site requests are not permitted.")
    guest_rate(request, "bootstrap")
    with service.transaction(request.app.state.db) as db:
        branch = public_branch(db, slug)
        service.active_policy(db, branch)
        session, token, csrf, seconds = security.bootstrap(
            db,
            settings,
            branch,
            request.cookies.get(security.COOKIE, ""),
        )
        now = utcnow()
        rows = db.scalars(
            scoped(db, Reservation, branch)
            .where(
                Reservation.guest_session_id == session.id,
            )
            .order_by(Reservation.created_at.desc(), Reservation.id)
            .limit(20)
        )
        result = {
            "csrf_token": csrf,
            "server_time": now,
            "timezone": branch.timezone,
            "items": [service.summary(row, now, branch.timezone) for row in rows],
        }
    response.set_cookie(
        security.COOKIE,
        token,
        max_age=seconds,
        path="/",
        httponly=True,
        samesite="lax",
        secure=settings.cookie_secure,
    )
    return result


@router.post(PUBLIC + "/reservations/holds", status_code=201)
def hold(slug: str, payload: Selection, request: Request) -> dict[str, Any]:
    token = security.guest_credentials(request)
    guest_rate(request, "command")
    settings = request.app.state.settings
    with service.transaction(request.app.state.db) as db:
        branch = service.lock_public_branch(db, slug)
        guest = security.session_for(db, branch, token)
        if guest is None:
            raise HTTPException(403, "Reservation session expired. Refresh and try again.")
        now = utcnow()
        command = service.Command(
            db, settings, branch, f"guest:{guest.id}", "hold", key(request), payload
        )
        row = service.allocate(command, payload, now, guest=guest)
        return service.summary(row, now, branch.timezone)


@router.get(PUBLIC + "/reservations/{handle}")
def own_status(slug: str, handle: UUID, request: Request) -> dict[str, Any]:
    guest_rate(request, "search")
    with service.transaction(request.app.state.db, read=True) as db:
        branch = public_branch(db, slug)
        guest = security.session_for(db, branch, request.cookies.get(security.COOKIE, ""))
        if guest is None:
            raise HTTPException(404, "Reservation not found.")
        return service.summary(
            service.reservation(db, branch, handle, guest), utcnow(), branch.timezone
        )


def guest_change(slug: str, handle: UUID, payload: Contact | Release, request: Request) -> Any:
    token = security.guest_credentials(request)
    guest_rate(request, "command")
    settings = request.app.state.settings
    with service.transaction(request.app.state.db) as db:
        branch = service.lock_public_branch(db, slug)
        guest = security.session_for(db, branch, token)
        if guest is None:
            raise HTTPException(404, "Reservation not found.")
        now = utcnow()
        row = service.reservation(db, branch, handle, guest)
        contact = payload if isinstance(payload, Contact) else None
        action = "confirm" if contact else "release"
        command = service.Command(
            db,
            settings,
            branch,
            f"guest:{guest.id}",
            f"{action}:{handle}",
            key(request),
            payload,
        )
        result = service.summary(
            service.guest_action(command, row, now, contact), now, branch.timezone
        )
    if result["state"] == "EXPIRED":
        return error_response(
            request, 409, "hold_expired", "The hold expired. Search again for a table."
        )
    return result


@router.post(PUBLIC + "/reservations/{handle}/confirm")
def confirm(slug: str, handle: UUID, payload: Contact, request: Request) -> Any:
    return guest_change(slug, handle, payload, request)


@router.post(PUBLIC + "/reservations/{handle}/release")
def release(slug: str, handle: UUID, payload: Release, request: Request) -> Any:
    return guest_change(slug, handle, payload, request)


@router.get(STAFF + "/booking-policies/current")
def current_policy(branch_id: UUID, request: Request) -> dict[str, Any]:
    with service.transaction(request.app.state.db, read=True) as db:
        branch, _ = authorize(db, request.cookies.get(STAFF_COOKIE, ""), branch_id, owner=True)
        saved = service.policy(db, branch)
        return {
            "version": saved.version if saved else 0,
            "terms": saved.terms if saved else None,
            "demo_enabled": request.app.state.settings.local_reservation_demo,
            "approved_terms": Terms().model_dump(),
        }


@router.post(STAFF + "/booking-policies", status_code=201)
def publish(branch_id: UUID, payload: Publication, request: Request) -> dict[str, Any]:
    cookie, csrf = mutation_credentials(request)
    with service.transaction(request.app.state.db) as db:
        branch, actor = authorize(db, cookie, branch_id, csrf=csrf, owner=True)
        security.local_demo(request.app.state.settings)
        return service.publish(db, branch, str(actor), payload, key(request), utcnow())


@router.get(STAFF + "/reservations/availability")
def staff_availability(
    branch_id: UUID, date: date, party_size: Party, request: Request
) -> dict[str, Any]:
    with service.transaction(request.app.state.db, read=True) as db:
        branch, _ = authorize(db, request.cookies.get(STAFF_COOKIE, ""), branch_id)
        security.local_demo(request.app.state.settings)
        return service.availability(db, branch, date, party_size, utcnow())


@router.get(STAFF + "/reservations")
def listing(
    branch_id: UUID,
    date: date,
    request: Request,
    status: Annotated[
        str | None, Query(pattern="^(HOLD|CONFIRMED|EXPIRED|CANCELLED|NO_SHOW)$")
    ] = None,
    limit: Annotated[int, Query(ge=1, le=100)] = 30,
    offset: Annotated[int, Query(ge=0, le=10000)] = 0,
) -> dict[str, Any]:
    from sqlalchemy import and_, or_

    with service.transaction(request.app.state.db, read=True) as db:
        branch, _ = authorize(db, request.cookies.get(STAFF_COOKIE, ""), branch_id)
        now = utcnow()
        start, end = day_bounds(branch, date)
        query = scoped(db, Reservation, branch).where(
            Reservation.starts_at >= start, Reservation.starts_at < end
        )
        timed_out = and_(Reservation.state == "HOLD", Reservation.expires_at <= now)
        if status == "EXPIRED":
            query = query.where(or_(Reservation.state == "EXPIRED", timed_out))
        elif status == "HOLD":
            query = query.where(Reservation.state == "HOLD", Reservation.expires_at > now)
        elif status:
            query = query.where(Reservation.state == status)
        rows = list(
            db.scalars(
                query.order_by(Reservation.starts_at, Reservation.id)
                .offset(offset)
                .limit(limit + 1)
            )
        )
        return {
            "items": [service.staff_summary(db, branch, row, now) for row in rows[:limit]],
            "has_more": len(rows) > limit,
        }


@router.post(STAFF + "/reservations", status_code=201)
def phone(branch_id: UUID, payload: PhoneBooking, request: Request) -> dict[str, Any]:
    cookie, csrf = mutation_credentials(request)
    settings = request.app.state.settings
    with service.transaction(request.app.state.db) as db:
        branch, actor = authorize(db, cookie, branch_id, csrf=csrf)
        security.local_demo(settings)
        now = utcnow()
        command = service.Command(
            db, settings, branch, f"staff:{actor}", "phone", key(request), payload
        )
        row = service.allocate(command, payload, now, contact=payload.contact)
        return service.staff_summary(db, branch, row, now)


@router.get(STAFF + "/reservations/{handle}")
def detail(branch_id: UUID, handle: UUID, request: Request) -> dict[str, Any]:
    with service.transaction(request.app.state.db, read=True) as db:
        branch, _ = authorize(db, request.cookies.get(STAFF_COOKIE, ""), branch_id)
        row = service.reservation(db, branch, handle)
        contact = db.scalar(
            scoped(db, ReservationContact, branch).where(
                ReservationContact.reservation_id == row.id,
            )
        )
        return {
            **service.staff_summary(db, branch, row, utcnow()),
            "contact": {"name": contact.name, "phone": contact.phone, "notes": contact.notes}
            if contact
            else None,
        }


def staff_change(
    branch_id: UUID, handle: UUID, payload: Cancellation | NoShow, request: Request
) -> dict[str, Any]:
    cookie, csrf = mutation_credentials(request)
    settings = request.app.state.settings
    with service.transaction(request.app.state.db) as db:
        branch, actor = authorize(db, cookie, branch_id, csrf=csrf)
        security.local_demo(settings)
        row = service.reservation(db, branch, handle)
        action = "cancel" if isinstance(payload, Cancellation) else "no-show"
        command = service.Command(
            db,
            settings,
            branch,
            f"staff:{actor}",
            f"{action}:{handle}",
            key(request),
            payload,
        )
        now = utcnow()
        return service.staff_summary(
            db, branch, service.staff_action(command, row, payload, now), now
        )


@router.post(STAFF + "/reservations/{handle}/cancel")
def cancel(
    branch_id: UUID, handle: UUID, payload: Cancellation, request: Request
) -> dict[str, Any]:
    return staff_change(branch_id, handle, payload, request)


@router.post(STAFF + "/reservations/{handle}/no-show")
def no_show(branch_id: UUID, handle: UUID, payload: NoShow, request: Request) -> dict[str, Any]:
    return staff_change(branch_id, handle, payload, request)

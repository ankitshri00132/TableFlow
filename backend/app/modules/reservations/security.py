from datetime import timedelta
from hmac import compare_digest
from hmac import digest as hmac_digest
from secrets import token_urlsafe

from fastapi import HTTPException, Request
from sqlalchemy import case, func, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import Settings
from app.core.security import digest, utcnow
from app.modules.configuration.service import scoped
from app.modules.organization.models import Branch
from app.modules.reservations.models import GuestSession, ReservationThrottle

COOKIE = "tableflow_reservation"
SESSION_SECONDS = 24 * 3600
LIMITS = {"bootstrap": 90, "search": 240, "command": 120}


def local_demo(settings: Settings) -> None:
    if not settings.local_reservation_demo:
        raise HTTPException(404, "Local demo reservations are unavailable.")


def signature(settings: Settings, purpose: str, value: str) -> str:
    return hmac_digest(
        settings.reservation_demo_secret.get_secret_value().encode(),
        f"{purpose}:{value}".encode(),
        "sha256",
    ).hex()


def session_for(db: Session, branch: Branch, token: str) -> GuestSession | None:
    if not token or len(token) > 128:
        return None
    return db.scalar(
        scoped(db, GuestSession, branch).where(
            GuestSession.token_hash == digest(token),
            GuestSession.revoked_at.is_(None),
            GuestSession.expires_at > utcnow(),
        )
    )


def bootstrap(
    db: Session, settings: Settings, branch: Branch, token: str
) -> tuple[GuestSession, str, str, int]:
    session = session_for(db, branch, token)
    now = utcnow()
    if session is None:
        token = token_urlsafe(32)
        session = GuestSession(
            org_id=branch.org_id,
            branch_id=branch.id,
            token_hash=digest(token),
            expires_at=now + timedelta(seconds=SESSION_SECONDS),
        )
        db.add(session)
        db.flush()
    seconds = max(1, int((session.expires_at - now).total_seconds()))
    return session, token, signature(settings, "csrf", token), seconds


def guest_credentials(request: Request) -> str:
    settings = request.app.state.settings
    token = request.cookies.get(COOKIE, "")
    csrf = request.headers.get("x-csrf-token", "")
    if (
        request.headers.get("origin") != settings.app_origin
        or request.headers.get("sec-fetch-site") == "cross-site"
        or not token
        or len(token) > 128
        or not csrf
        or len(csrf) > 128
        or not compare_digest(signature(settings, "csrf", token), csrf)
    ):
        raise HTTPException(403, "Security check failed. Refresh and try again.")
    return token


def throttle(factory: sessionmaker[Session], request: Request, action: str) -> None:
    settings = request.app.state.settings
    # The proxy peer is shared. Only known sessions get a per-browser bucket.
    peer = request.client.host if request.client else "unknown"
    token = request.cookies.get(COOKIE, "")
    window = int(utcnow().timestamp()) // 60
    with factory.begin() as db:
        buckets = [(f"{action}:peer:{peer}", LIMITS[action])]
        session = None
        if token and len(token) <= 128:
            session = db.scalar(
                select(GuestSession.id).where(
                    GuestSession.token_hash == digest(token),
                    GuestSession.revoked_at.is_(None),
                    GuestSession.expires_at > utcnow(),
                )
            )
        if session:
            buckets.append((f"{action}:session:{session}", 30))
        limited = False
        for name, limit in buckets:
            stmt = insert(ReservationThrottle).values(
                bucket=signature(settings, "throttle", name),
                window=window,
                count=1,
            )
            # A stale waiter in the previous window cannot reset the current window.
            statement = stmt.on_conflict_do_update(
                index_elements=[ReservationThrottle.bucket],
                set_={
                    "window": func.greatest(ReservationThrottle.window, window),
                    "count": case(
                        (ReservationThrottle.window < window, 1),
                        else_=ReservationThrottle.count + 1,
                    ),
                },
            ).returning(ReservationThrottle.count)
            count = db.scalar(statement)
            limited |= bool(count and count > limit)
    if limited:
        retry = max(1, (window + 1) * 60 - int(utcnow().timestamp()))
        raise HTTPException(
            429, "Too many reservation requests.", headers={"Retry-After": str(retry)}
        )

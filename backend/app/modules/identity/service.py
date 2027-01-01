from datetime import timedelta
from secrets import compare_digest, token_urlsafe

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import Settings
from app.core.security import digest, dummy_hash, utcnow, verify_password
from app.modules.identity.models import BranchGrant, LoginThrottle, Membership, StaffSession, User
from app.modules.identity.schemas import Identity, Scope
from app.modules.organization.models import Branch, Organization


def find_session(db: Session, token: str, *, lock: bool = False) -> StaffSession | None:
    statement = select(StaffSession).where(
        StaffSession.token_hash == digest(token),
        StaffSession.revoked_at.is_(None),
        StaffSession.expires_at > utcnow(),
    )
    if lock:
        statement = statement.with_for_update()
    return db.scalar(statement)


def issue_csrf(factory: sessionmaker[Session], cookie: str | None) -> tuple[str, str, int]:
    token = cookie or ""
    csrf = token_urlsafe(32)
    now = utcnow()
    with factory.begin() as db:
        session = find_session(db, token, lock=True) if token else None
        if session is None:
            token = token_urlsafe(32)
            session = StaffSession(
                token_hash=digest(token),
                user_id=None,
                csrf_hash=digest(csrf),
                created_at=now,
                expires_at=now + timedelta(minutes=15),
            )
            db.add(session)
        else:
            session.csrf_hash = digest(csrf)
        seconds = max(1, int((session.expires_at - now).total_seconds()))
    return token, csrf, seconds


def require_csrf(db: Session, cookie: str, csrf: str) -> StaffSession:
    session = find_session(db, cookie, lock=True)
    if session is None or not compare_digest(session.csrf_hash, digest(csrf)):
        raise HTTPException(403, "Security check failed. Refresh and try again.")
    return session


def record_attempt(factory: sessionmaker[Session], settings: Settings, email: str, ip: str) -> None:
    now = utcnow()
    limited = False
    # Stable ordering prevents lock-order inversion for requests sharing one bucket.
    buckets = sorted(
        [
            (digest("email:" + email), settings.login_limit),
            (digest("ip:" + ip), settings.login_limit * 10),
        ]
    )
    with factory.begin() as db:
        for key, limit in buckets:
            db.execute(
                insert(LoginThrottle)
                .values(
                    bucket_hash=key,
                    window_start=now,
                    attempts=0,
                )
                .on_conflict_do_nothing()
            )
            bucket = db.scalar(
                select(LoginThrottle)
                .where(
                    LoginThrottle.bucket_hash == key,
                )
                .with_for_update()
            )
            assert bucket is not None
            if bucket.window_start + timedelta(seconds=settings.login_window_seconds) <= now:
                bucket.window_start, bucket.attempts = now, 0
            if bucket.attempts >= limit:
                limited = True
            else:
                bucket.attempts += 1
    # Failure must not roll back the persistent throttle update.
    if limited:
        raise HTTPException(
            429,
            "Too many sign-in attempts. Try again later.",
            headers={"Retry-After": str(settings.login_window_seconds)},
        )


def authenticate(
    factory: sessionmaker[Session],
    settings: Settings,
    cookie: str,
    csrf: str,
    email: str,
    password: str,
    ip: str,
) -> tuple[str, str]:
    with factory.begin() as db:
        require_csrf(db, cookie, csrf)
    record_attempt(factory, settings, email, ip)
    with factory() as db:
        user = db.scalar(select(User).where(User.normalized_email == email))
        encoded = user.password_hash if user else dummy_hash
        user_id = user.id if user and user.active else None
    valid = verify_password(password, encoded)
    if not valid or user_id is None:
        raise HTTPException(401, "Email or password is incorrect.")
    new_token, new_csrf = token_urlsafe(32), token_urlsafe(32)
    now = utcnow()
    with factory.begin() as db:
        old = require_csrf(db, cookie, csrf)
        # Recheck user state after the password work, before issuing the session.
        current_user = db.get(User, user_id)
        if current_user is None or not current_user.active:
            raise HTTPException(401, "Email or password is incorrect.")
        old.revoked_at = now
        db.add(
            StaffSession(
                token_hash=digest(new_token),
                csrf_hash=digest(new_csrf),
                user_id=user_id,
                created_at=now,
                expires_at=now + timedelta(hours=settings.session_hours),
            )
        )
    return new_token, new_csrf


def identity(factory: sessionmaker[Session], cookie: str) -> Identity:
    with factory() as db:
        session = find_session(db, cookie)
        user = db.get(User, session.user_id) if session and session.user_id else None
        if user is None or not user.active:
            raise HTTPException(401, "Please sign in.")
        rows = db.execute(
            select(Membership, Branch)
            .join(
                BranchGrant,
                (BranchGrant.membership_id == Membership.id)
                & (BranchGrant.org_id == Membership.org_id),
            )
            .join(
                Branch, (Branch.id == BranchGrant.branch_id) & (Branch.org_id == BranchGrant.org_id)
            )
            .join(
                Organization,
                Organization.id == Membership.org_id,
            )
            .where(
                Membership.user_id == user.id,
                Membership.active.is_(True),
                Branch.active.is_(True),
                Organization.active.is_(True),
            )
            .order_by(Branch.name, Branch.id)
        ).all()
        scopes = [
            Scope(organization_id=m.org_id, branch_id=b.id, branch_name=b.name, role=m.role)
            for m, b in rows
        ]
        if not scopes:
            raise HTTPException(403, "No active branch access. Contact the owner.")
        return Identity(user_id=user.id, email=user.normalized_email, scopes=scopes)


def logout(factory: sessionmaker[Session], cookie: str, csrf: str) -> None:
    with factory.begin() as db:
        session = require_csrf(db, cookie, csrf)
        session.revoked_at = utcnow()

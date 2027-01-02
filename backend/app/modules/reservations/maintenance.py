"""Bounded local demo hold expiry and explicit retention maintenance."""

import argparse
from datetime import datetime, timedelta
from time import sleep

from sqlalchemy import delete, func
from sqlalchemy.engine import make_url
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import Settings
from app.core.db import session_factory
from app.core.security import utcnow
from app.modules.configuration.service import scoped
from app.modules.organization.models import Branch
from app.modules.reservations.models import Allocation, Reservation, ReservationContact
from app.modules.reservations.service import expire, lock_public_branch, transaction

BATCH = 100


def scrub_contacts(db: Session, branch: Branch, now: datetime) -> int:
    """Retain contact through 30 days after the later of occupied end or terminal action."""
    cutoff = now - timedelta(days=30)
    eligible = (
        scoped(db, ReservationContact, branch)
        .join(
            Reservation,
            Reservation.id == ReservationContact.reservation_id,
        )
        .join(Allocation, Allocation.reservation_id == Reservation.id)
        .where(
            Reservation.state.in_(("CONFIRMED", "CANCELLED", "NO_SHOW")),
            func.greatest(Allocation.ends_at, Reservation.terminal_at) <= cutoff,
        )
        .with_only_columns(ReservationContact.id)
        .order_by(ReservationContact.id)
        .limit(BATCH)
    )
    removed = db.scalars(
        delete(ReservationContact)
        .where(
            ReservationContact.id.in_(eligible),
        )
        .returning(ReservationContact.id)
    ).all()
    return len(removed)


def run_batch(factory: sessionmaker[Session], *, scrub: bool) -> int:
    with transaction(factory) as db:
        branch = lock_public_branch(db, "juniper-table")
        now = utcnow()
        return scrub_contacts(db, branch, now) if scrub else expire(db, branch, now, limit=BATCH)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=["expire", "scrub-contacts"])
    parser.add_argument("--watch", action="store_true", help="Sweep expiry once each minute.")
    args = parser.parse_args()
    scrub = args.command == "scrub-contacts"
    if scrub and args.watch:
        parser.error("Contact scrubbing must be invoked explicitly.")
    settings = Settings()
    if not settings.local_reservation_demo or make_url(settings.database_url).host not in {
        "localhost",
        "127.0.0.1",
    }:
        raise SystemExit("Reservation maintenance requires an enabled localhost demo.")
    factory = session_factory(settings)
    try:
        while True:
            affected = run_batch(factory, scrub=scrub)
            print(f"Reservation maintenance affected {affected} record(s).", flush=True)
            if not args.watch:
                break
            sleep(60)
    except KeyboardInterrupt:
        pass
    finally:
        factory.kw["bind"].dispose()


if __name__ == "__main__":
    main()

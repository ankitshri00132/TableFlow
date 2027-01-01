"""Explicit local fixture provisioning. No public registration endpoint."""

import argparse
from getpass import getpass

from sqlalchemy import select
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import Settings
from app.core.db import session_factory
from app.core.security import passwords
from app.modules.identity.models import BranchGrant, Membership, User
from app.modules.organization.constants import BRANCH_ID as BRANCH_ID
from app.modules.organization.constants import ORG_ID as ORG_ID
from app.modules.organization.models import Branch, Organization


def seed(factory: sessionmaker[Session], credentials: dict[str, str]) -> None:
    with factory.begin() as db:
        org = db.get(Organization, ORG_ID)
        if org is None:
            db.add(Organization(id=ORG_ID, name="Juniper Table"))
            db.flush()
        if db.get(Branch, BRANCH_ID) is None:
            db.add(
                Branch(
                    id=BRANCH_ID,
                    org_id=ORG_ID,
                    slug="juniper-table",
                    name="Juniper Table",
                    timezone="Asia/Kolkata",
                )
            )
            db.flush()
        for role, password in credentials.items():
            email = f"{role}@juniper.example"
            # Existing accounts are never updated or granted new permissions implicitly.
            if db.scalar(select(User).where(User.normalized_email == email)) is not None:
                continue
            user = User(normalized_email=email, password_hash=passwords.hash(password))
            db.add(user)
            db.flush()
            member = Membership(org_id=ORG_ID, user_id=user.id, role=role)
            db.add(member)
            db.flush()
            db.add(BranchGrant(org_id=ORG_ID, membership_id=member.id, branch_id=BRANCH_ID))


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=["seed-dev", "seed-manager", "seed-configuration"])
    args = parser.parse_args()
    settings = Settings()
    if settings.app_env != "development":
        raise SystemExit("seed-dev is permitted only in development.")
    factory = session_factory(settings)
    if args.command == "seed-configuration":
        from app.modules.configuration.seed import seed_configuration

        seed_configuration(factory, environment=settings.app_env)
        print("Approved fictional configuration ready. Existing records were preserved.")
        return
    credentials: dict[str, str] = {}
    for role in ("manager",) if args.command == "seed-manager" else ("owner", "kitchen"):
        with factory() as db:
            exists = db.scalar(
                select(User.id).where(
                    User.normalized_email == f"{role}@juniper.example",
                )
            )
        if exists is not None:
            print(f"{role} account already exists; left unchanged.")
            continue
        password = getpass(f"Choose {role} password (12-128 characters): ")
        confirm = getpass("Confirm password: ")
        if not 12 <= len(password) <= 128 or password != confirm:
            raise SystemExit("Password length or confirmation invalid; no data changed.")
        credentials[role] = password
    seed(factory, credentials)
    print("Local fictional identity fixture ready. Existing credentials were preserved.")


if __name__ == "__main__":
    main()

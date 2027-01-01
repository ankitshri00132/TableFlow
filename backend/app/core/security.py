from datetime import UTC, datetime
from hashlib import sha256
from secrets import token_urlsafe

from pwdlib import PasswordHash
from pwdlib.exceptions import UnknownHashError

passwords = PasswordHash.recommended()
# One dummy hash per process to avoid skipping password verification for unknown users.
dummy_hash = passwords.hash(token_urlsafe(32))


def utcnow() -> datetime:
    return datetime.now(UTC)


def digest(value: str) -> str:
    return sha256(value.encode()).hexdigest()


def verify_password(value: str, encoded: str) -> bool:
    try:
        return passwords.verify(value, encoded)
    except UnknownHashError, ValueError:
        return False

from pathlib import Path
from typing import Literal
from urllib.parse import urlparse

from pydantic import Field, SecretStr, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

ROOT = Path(__file__).resolve().parents[3]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=ROOT / ".env", extra="ignore")

    app_env: Literal["development", "test", "production"] = "development"
    database_url: str = "postgresql+psycopg://invalid@127.0.0.1:5432/not_configured"
    app_origin: str = "http://localhost:3000"
    cookie_secure: bool = False
    session_hours: int = Field(default=8, ge=1, le=24)
    login_limit: int = Field(default=5, ge=1, le=100)
    login_window_seconds: int = Field(default=900, ge=1)
    reservation_demo_enabled: bool = False
    reservation_demo_secret: SecretStr = SecretStr("")

    @property
    def local_reservation_demo(self) -> bool:
        return (
            self.reservation_demo_enabled
            and self.app_env in {"development", "test"}
            and urlparse(self.app_origin).hostname in {"localhost", "127.0.0.1"}
            and urlparse(self.database_url).hostname in {"localhost", "127.0.0.1"}
            and len(self.reservation_demo_secret.get_secret_value()) >= 32
        )

    @model_validator(mode="after")
    def validate_security(self) -> Settings:
        origin = urlparse(self.app_origin)
        if origin.scheme not in {"http", "https"} or not origin.netloc:
            raise ValueError("APP_ORIGIN must be an HTTP(S) origin")
        if origin.path or origin.query or origin.fragment or origin.username:
            raise ValueError("APP_ORIGIN must contain only scheme and host/port")
        if not self.database_url.startswith("postgresql+psycopg://"):
            raise ValueError("Only PostgreSQL with Psycopg is supported")
        if self.app_env == "production" and (not self.cookie_secure or origin.scheme != "https"):
            raise ValueError("Production requires HTTPS and secure cookies")
        if not self.cookie_secure and origin.hostname not in {"localhost", "127.0.0.1"}:
            raise ValueError("Insecure cookies are permitted only on localhost")
        return self

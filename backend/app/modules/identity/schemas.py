from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator


class LoginInput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    email: str = Field(min_length=3, max_length=254)
    password: str = Field(min_length=1, max_length=128)

    @field_validator("email")
    @classmethod
    def normalize_email(cls, value: str) -> str:
        value = value.strip().lower()
        if "@" not in value or any(char.isspace() for char in value):
            raise ValueError("Invalid staff email")
        return value


class Scope(BaseModel):
    organization_id: UUID
    branch_id: UUID
    branch_name: str
    role: str


class Identity(BaseModel):
    user_id: UUID
    email: str
    scopes: list[Scope]


class CsrfResponse(BaseModel):
    csrf_token: str


class AccessResponse(BaseModel):
    branch_id: UUID
    allowed: bool
    message: str

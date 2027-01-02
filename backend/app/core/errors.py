from uuid import uuid4

from fastapi import Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException


def error_response(request: Request, status: int, code: str, message: str) -> JSONResponse:
    return JSONResponse(
        status_code=status,
        content={
            "code": code,
            "message": message,
            "correlation_id": getattr(request.state, "correlation_id", str(uuid4())),
        },
    )


async def http_error(request: Request, exc: Exception) -> JSONResponse:
    assert isinstance(exc, HTTPException)
    codes = {
        401: "unauthenticated",
        403: "forbidden",
        404: "not_found",
        409: "configuration_conflict",
        429: "rate_limited",
    }
    response = error_response(
        request,
        exc.status_code,
        getattr(exc, "code", codes.get(exc.status_code, "error")),
        str(exc.detail),
    )
    if exc.headers:
        response.headers.update(exc.headers)
    return response


async def validation_error(request: Request, exc: Exception) -> JSONResponse:
    # Pydantic's default errors include the submitted input, potentially a password.
    if isinstance(exc, RequestValidationError) and any(
        error["type"] == "reservation_phone_digits" for error in exc.errors()
    ):
        return error_response(
            request, 422, "invalid_input", "Enter exactly 10 digits (0–9) after +91."
        )
    return error_response(request, 422, "invalid_input", "Check the submitted fields.")

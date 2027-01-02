from collections.abc import Awaitable, Callable
from uuid import uuid4

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from starlette.exceptions import HTTPException
from starlette.responses import Response

from app.core.config import Settings
from app.core.db import session_factory
from app.core.errors import error_response, http_error, validation_error
from app.modules.configuration.routes import router as configuration_router
from app.modules.identity.routes import router as identity_router
from app.modules.reservations.routes import router as reservation_router


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or Settings()
    application = FastAPI(title="TableFlow", version="0.1.0")
    application.state.settings = settings
    application.state.db = session_factory(settings)
    application.include_router(identity_router)
    application.include_router(configuration_router)
    application.include_router(reservation_router)
    application.add_exception_handler(HTTPException, http_error)
    application.add_exception_handler(RequestValidationError, validation_error)

    @application.middleware("http")
    async def safe_response(
        request: Request, call_next: Callable[[Request], Awaitable[Response]]
    ) -> Response:
        request.state.correlation_id = str(uuid4())
        try:
            response = await call_next(request)
        except Exception:
            # No request body, cookie, credential or database URL in error responses/logs.
            response = error_response(request, 500, "internal_error", "Request could not complete.")
        response.headers["X-Correlation-ID"] = request.state.correlation_id
        response.headers["Cache-Control"] = "no-store"
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["Referrer-Policy"] = "no-referrer"
        return response

    @application.get("/health/live")
    def live() -> dict[str, str]:
        return {"status": "alive"}

    @application.get("/health/ready")
    def ready() -> JSONResponse:
        try:
            with application.state.db() as db:
                revision = db.execute(text("SELECT version_num FROM alembic_version")).scalar_one()
            if revision != "0003_reservations":
                raise ValueError("Schema revision mismatch")
        except SQLAlchemyError, ValueError:
            return JSONResponse(status_code=503, content={"status": "not_ready"})
        return JSONResponse(content={"status": "ready"})

    @application.get("/api/v1/public/info")
    def public_info() -> dict[str, str]:
        return {
            "name": "Juniper Table",
            "timezone": "Asia/Kolkata",
            "stage": "M1 foundation prototype",
        }

    return application


app = create_app()

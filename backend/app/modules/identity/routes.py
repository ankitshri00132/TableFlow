from uuid import UUID

from fastapi import APIRouter, HTTPException, Request, Response

from app.modules.identity import service
from app.modules.identity.schemas import AccessResponse, CsrfResponse, Identity, LoginInput

router = APIRouter(prefix="/api/v1")
COOKIE = "tableflow_session"


def set_cookie(request: Request, response: Response, token: str, seconds: int) -> None:
    response.set_cookie(
        COOKIE,
        token,
        max_age=seconds,
        httponly=True,
        secure=request.app.state.settings.cookie_secure,
        samesite="lax",
        path="/",
    )


def mutation_credentials(request: Request) -> tuple[str, str]:
    if request.headers.get("origin") != request.app.state.settings.app_origin:
        raise HTTPException(403, "Request origin is not permitted.")
    cookie, csrf = request.cookies.get(COOKIE), request.headers.get("x-csrf-token")
    if not cookie or not csrf or len(cookie) > 128 or len(csrf) > 128:
        raise HTTPException(403, "Security check failed. Refresh and try again.")
    return cookie, csrf


@router.get("/auth/csrf", response_model=CsrfResponse)
def csrf(request: Request, response: Response) -> CsrfResponse:
    origin = request.headers.get("origin")
    if origin is not None and origin != request.app.state.settings.app_origin:
        raise HTTPException(403, "Request origin is not permitted.")
    if request.headers.get("sec-fetch-site") == "cross-site":
        raise HTTPException(403, "Cross-site requests are not permitted.")
    token, value, seconds = service.issue_csrf(
        request.app.state.db,
        request.cookies.get(COOKIE),
    )
    set_cookie(request, response, token, seconds)
    return CsrfResponse(csrf_token=value)


@router.post("/auth/login", response_model=CsrfResponse)
def login(payload: LoginInput, request: Request, response: Response) -> CsrfResponse:
    cookie, csrf = mutation_credentials(request)
    settings = request.app.state.settings
    token, new_csrf = service.authenticate(
        request.app.state.db,
        settings,
        cookie,
        csrf,
        payload.email,
        payload.password,
        request.client.host if request.client else "unknown",
    )
    set_cookie(request, response, token, settings.session_hours * 3600)
    return CsrfResponse(csrf_token=new_csrf)


@router.post("/auth/logout", status_code=204)
def logout(request: Request) -> Response:
    cookie, csrf = mutation_credentials(request)
    service.logout(request.app.state.db, cookie, csrf)
    response = Response(status_code=204)
    response.delete_cookie(
        COOKIE,
        path="/",
        secure=request.app.state.settings.cookie_secure,
        httponly=True,
        samesite="lax",
    )
    return response


@router.get("/me", response_model=Identity)
def me(request: Request) -> Identity:
    return service.identity(request.app.state.db, request.cookies.get(COOKIE, ""))


@router.get("/branches/{branch_id}/access-check", response_model=AccessResponse)
def access_check(branch_id: UUID, request: Request) -> AccessResponse:
    actor = me(request)
    scope = next((scope for scope in actor.scopes if scope.branch_id == branch_id), None)
    if scope is None:
        raise HTTPException(404, "Branch not found.")
    if scope.role != "owner":
        raise HTTPException(403, "This foundation check requires the owner role.")
    return AccessResponse(
        branch_id=branch_id,
        allowed=True,
        message="Owner and branch access verified by the backend.",
    )

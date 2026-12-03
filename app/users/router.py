import hmac
import secrets
from typing import Annotated
from urllib.parse import urlparse

from fastapi import (
    APIRouter,
    Body,
    Cookie,
    Depends,
    HTTPException,
    Query,
    Request,
    Response,
    status,
)
from fastapi.responses import RedirectResponse

from app.users.dependencies import (
    create_access_token,
    get_google_oauth_service,
    get_user_service,
    get_yandex_oauth_service,
)
from app.users.domain import (
    IncorrectPassword,
    OAuthAccountConflict,
    UserAlreadyExists,
    UserNotFound,
)
from app.users.oauth import OAuthService
from app.users.oauth_provider import (
    OAuthConfigurationError,
    OAuthIdentityError,
    OAuthProviderError,
)
from app.users.schemas import (
    TokenResponse,
    UserCreateSchema,
    UserLoginSchema,
)
from app.users.service import (
    UserService,
)

router = APIRouter(prefix="/auth", tags=["auth"])


def _oauth_state_cookie(provider: str) -> str:
    return f"{provider}_oauth_state"


def _start_oauth_login(
    request: Request,
    oauth_service: OAuthService,
    provider: str,
) -> RedirectResponse:
    request_host = request.url.hostname
    callback_host = urlparse(oauth_service.redirect_uri).hostname
    local_hosts = {"localhost", "127.0.0.1"}
    if (
        request_host in local_hosts
        and callback_host in local_hosts
        and request_host != callback_host
    ):
        netloc = callback_host
        if request.url.port is not None:
            netloc = f"{netloc}:{request.url.port}"
        return RedirectResponse(str(request.url.replace(netloc=netloc)))

    state = secrets.token_urlsafe(32)
    try:
        authorization_url = oauth_service.get_authorization_url(state)
    except OAuthConfigurationError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=str(exc),
        ) from exc

    response = RedirectResponse(authorization_url)
    response.set_cookie(
        _oauth_state_cookie(provider),
        state,
        max_age=600,
        path=f"/auth/{provider}/callback",
        secure=oauth_service.redirect_uri.startswith("https://"),
        httponly=True,
        samesite="lax",
    )
    return response


async def _finish_oauth_login(
    response: Response,
    oauth_service: OAuthService,
    provider: str,
    code: str | None,
    state: str | None,
    error: str | None,
    state_cookie: str | None,
) -> TokenResponse:
    cookie_name = _oauth_state_cookie(provider)
    cookie_path = f"/auth/{provider}/callback"
    if error or not state or not state_cookie or not hmac.compare_digest(state, state_cookie):
        response.delete_cookie(cookie_name, path=cookie_path)
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid OAuth state",
        )
    response.delete_cookie(cookie_name, path=cookie_path)
    if not code:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="OAuth authorization code is missing",
        )

    try:
        user = await oauth_service.login_with_code(code)
    except OAuthConfigurationError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=str(exc),
        ) from exc
    except OAuthIdentityError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="OAuth provider did not return a valid email identity",
        ) from None
    except OAuthProviderError as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="OAuth provider request failed",
        ) from exc
    except OAuthAccountConflict:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="OAuth account is already linked to another user",
        ) from None

    return TokenResponse(
        user_id=user.id,
        access_token=create_access_token({"user_id": user.id}),
    )


@router.post(
    "/register",
    response_model=TokenResponse,
    status_code=status.HTTP_201_CREATED,
)
async def register_user(
    user_data: Annotated[UserCreateSchema, Body()],
    user_service: Annotated[UserService, Depends(get_user_service)],
) -> TokenResponse:
    try:
        user = await user_service.create_user(
            user_data.username,
            user_data.password,
            user_data.email,
        )
    except UserAlreadyExists:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Username or email already exists",
        ) from None

    return TokenResponse(
        user_id=user.id,
        access_token=create_access_token({"user_id": user.id}),
    )


@router.get("/google/login")
def google_login(
    request: Request,
    oauth_service: Annotated[
        OAuthService,
        Depends(get_google_oauth_service),
    ],
) -> RedirectResponse:
    return _start_oauth_login(request, oauth_service, "google")


@router.get("/google/callback", response_model=TokenResponse)
async def google_callback(
    response: Response,
    oauth_service: Annotated[
        OAuthService,
        Depends(get_google_oauth_service),
    ],
    code: Annotated[str | None, Query()] = None,
    state: Annotated[str | None, Query()] = None,
    error: Annotated[str | None, Query()] = None,
    state_cookie: Annotated[
        str | None,
        Cookie(alias="google_oauth_state"),
    ] = None,
) -> TokenResponse:
    return await _finish_oauth_login(
        response,
        oauth_service,
        "google",
        code,
        state,
        error,
        state_cookie,
    )


@router.get("/yandex/login")
def yandex_login(
    request: Request,
    oauth_service: Annotated[
        OAuthService,
        Depends(get_yandex_oauth_service),
    ],
) -> RedirectResponse:
    return _start_oauth_login(request, oauth_service, "yandex")


@router.get("/yandex/callback", response_model=TokenResponse)
async def yandex_callback(
    response: Response,
    oauth_service: Annotated[
        OAuthService,
        Depends(get_yandex_oauth_service),
    ],
    code: Annotated[str | None, Query()] = None,
    state: Annotated[str | None, Query()] = None,
    error: Annotated[str | None, Query()] = None,
    state_cookie: Annotated[
        str | None,
        Cookie(alias="yandex_oauth_state"),
    ] = None,
) -> TokenResponse:
    return await _finish_oauth_login(
        response,
        oauth_service,
        "yandex",
        code,
        state,
        error,
        state_cookie,
    )


@router.post("/login", response_model=TokenResponse)
async def login(
    user_data: Annotated[UserLoginSchema, Body()],
    user_service: Annotated[UserService, Depends(get_user_service)],
) -> TokenResponse:
    try:
        user = await user_service.login(user_data.username, user_data.password)
    except (UserNotFound, IncorrectPassword):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid username or password",
        ) from None
    return TokenResponse(
        user_id=user.id,
        access_token=create_access_token({"user_id": user.id}),
    )

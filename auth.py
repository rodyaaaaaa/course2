import hmac
import secrets
from typing import Annotated
from urllib.parse import urlencode

import httpx
from fastapi import (
    APIRouter,
    Body,
    Cookie,
    Depends,
    HTTPException,
    Query,
    Response,
    status,
)
from fastapi.responses import RedirectResponse

from dependency import get_user_service
from schemas import (
    TokenResponse,
    UserCreateSchema,
    UserLoginSchema,
)
from security import create_access_token
from service.user import (
    IncorrectPassword,
    GoogleAccountConflict,
    UserAlreadyExists,
    UserNotFound,
    UserService,
)
from settings import settings

router = APIRouter(prefix="/auth", tags=["auth"])

GOOGLE_AUTH_URL = "https://accounts.google.com/o/oauth2/v2/auth"
GOOGLE_TOKEN_URL = "https://oauth2.googleapis.com/token"
GOOGLE_USERINFO_URL = "https://www.googleapis.com/oauth2/v2/userinfo"
GOOGLE_STATE_COOKIE = "google_oauth_state"


def _require_google_oauth_config() -> None:
    if not settings.google_client_id or not settings.google_client_secret:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Google OAuth is not configured",
        )


@router.post(
    "/register",
    response_model=TokenResponse,
    status_code=status.HTTP_201_CREATED,
)
def register_user(
    user_data: Annotated[UserCreateSchema, Body()],
    user_service: Annotated[UserService, Depends(get_user_service)],
) -> TokenResponse:
    try:
        user = user_service.create_user(user_data.username, user_data.password)
    except UserAlreadyExists:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Username already exists",
        ) from None

    return TokenResponse(
        user_id=user.id,
        access_token=create_access_token({"user_id": user.id}),
    )


@router.get("/google/login")
def google_login() -> RedirectResponse:
    _require_google_oauth_config()
    state = secrets.token_urlsafe(32)
    query = urlencode(
        {
            "client_id": settings.google_client_id,
            "redirect_uri": settings.google_redirect_uri,
            "response_type": "code",
            "scope": "openid email profile",
            "state": state,
        }
    )
    response = RedirectResponse(f"{GOOGLE_AUTH_URL}?{query}")
    response.set_cookie(
        GOOGLE_STATE_COOKIE,
        state,
        max_age=600,
        path="/auth/google/callback",
        secure=settings.google_redirect_uri.startswith("https://"),
        httponly=True,
        samesite="lax",
    )
    return response


@router.get("/google/callback", response_model=TokenResponse)
async def google_callback(
    response: Response,
    user_service: Annotated[UserService, Depends(get_user_service)],
    code: Annotated[str | None, Query()] = None,
    state: Annotated[str | None, Query()] = None,
    error: Annotated[str | None, Query()] = None,
    state_cookie: Annotated[
        str | None,
        Cookie(alias=GOOGLE_STATE_COOKIE),
    ] = None,
) -> TokenResponse:
    if error or not state or not state_cookie or not hmac.compare_digest(
        state,
        state_cookie,
    ):
        response.delete_cookie(GOOGLE_STATE_COOKIE, path="/auth/google/callback")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid Google OAuth state",
        )
    response.delete_cookie(GOOGLE_STATE_COOKIE, path="/auth/google/callback")
    if not code:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Google authorization code is missing",
        )
    _require_google_oauth_config()

    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            token_response = await client.post(
                GOOGLE_TOKEN_URL,
                data={
                    "code": code,
                    "client_id": settings.google_client_id,
                    "client_secret": settings.google_client_secret,
                    "redirect_uri": settings.google_redirect_uri,
                    "grant_type": "authorization_code",
                },
            )
            token_response.raise_for_status()
            token_data = token_response.json()
            if not isinstance(token_data, dict):
                raise HTTPException(
                    status_code=status.HTTP_502_BAD_GATEWAY,
                    detail="Google returned an invalid token response",
                )
            google_access_token = token_data.get("access_token")
            if not isinstance(google_access_token, str):
                raise HTTPException(
                    status_code=status.HTTP_502_BAD_GATEWAY,
                    detail="Google did not return an access token",
                )

            userinfo_response = await client.get(
                GOOGLE_USERINFO_URL,
                headers={"Authorization": f"Bearer {google_access_token}"},
            )
            userinfo_response.raise_for_status()
            userinfo = userinfo_response.json()
    except httpx.HTTPError as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Google OAuth request failed",
        ) from exc
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Google returned an invalid response",
        ) from exc

    if not isinstance(userinfo, dict):
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Google returned invalid user information",
        )

    google_id = userinfo.get("id")
    email = userinfo.get("email")
    email_is_verified = (
        userinfo.get("verified_email") is True
        or userinfo.get("email_verified") is True
    )
    if (
        not isinstance(google_id, str)
        or not google_id
        or not isinstance(email, str)
        or not email
        or "@" not in email
        or len(email) > 320
        or not email_is_verified
    ):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Google account does not provide a verified email",
        )

    try:
        user = user_service.login_with_google(google_id, email.lower())
    except GoogleAccountConflict:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Google account is already linked to another user",
        ) from None

    return TokenResponse(
        user_id=user.id,
        access_token=create_access_token({"user_id": user.id}),
    )


@router.post("/login", response_model=TokenResponse)
def login(
    user_data: Annotated[UserLoginSchema, Body()],
    user_service: Annotated[UserService, Depends(get_user_service)],
) -> TokenResponse:
    try:
        user = user_service.login(user_data.username, user_data.password)
    except (UserNotFound, IncorrectPassword):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid username or password",
        ) from None
    return TokenResponse(
        user_id=user.id,
        access_token=create_access_token({"user_id": user.id}),
    )

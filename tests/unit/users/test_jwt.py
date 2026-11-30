from datetime import datetime, timezone

import jwt

from app.users.dependencies import create_access_token, decode_access_token


def test_create_access_token_contains_user_id_and_future_expiration(settings):
    token = create_access_token({"user_id": 7})
    payload = jwt.decode(
        token,
        settings.secret_key,
        algorithms=[settings.algorithm],
    )

    assert payload["user_id"] == 7
    expiration = datetime.fromtimestamp(payload["exp"], tz=timezone.utc)
    assert expiration > datetime.now(timezone.utc)


def test_decode_access_token_returns_signed_payload():
    token = create_access_token({"user_id": 19})

    assert decode_access_token(token)["user_id"] == 19


def test_decode_access_token_rejects_invalid_signature(settings):
    token = jwt.encode(
        {"user_id": 1},
        "different-secret-that-is-long-enough",
        algorithm=settings.algorithm,
    )

    try:
        decode_access_token(token)
    except jwt.InvalidTokenError:
        pass
    else:
        raise AssertionError("Invalid token signature was accepted")

import pytest
import jwt
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from models import Base
from repository import UserRepository
from security import create_access_token, decode_access_token
from settings import settings
from service.user import (
    IncorrectPassword,
    UserAlreadyExists,
    UserNotFound,
    UserService,
)


@pytest.fixture
def user_service():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)

    with Session(engine) as db:
        yield UserService(UserRepository(db))

    engine.dispose()


def test_create_user_hashes_password_and_login_returns_user(user_service):
    user = user_service.create_user("alice", "secret")

    assert user.password != "secret"
    logged_in_user = user_service.login("alice", "secret")
    assert logged_in_user.id == user.id


def test_create_user_rejects_duplicate_username(user_service):
    user_service.create_user("alice", "secret")

    with pytest.raises(UserAlreadyExists):
        user_service.create_user("alice", "different")


def test_login_rejects_unknown_user_and_wrong_password(user_service):
    with pytest.raises(UserNotFound):
        user_service.login("missing", "secret")

    user_service.create_user("alice", "secret")
    with pytest.raises(IncorrectPassword):
        user_service.login("alice", "wrong")


def test_access_token_contains_user_id_and_expiration():
    token = create_access_token({"user_id": 42})

    payload = decode_access_token(token)
    assert payload["user_id"] == 42
    assert "exp" in payload


def test_access_token_rejects_invalid_signature():
    token = jwt.encode(
        {"user_id": 42},
        "wrong-secret-that-is-long-enough",
        algorithm=settings.algorithm,
    )

    with pytest.raises(jwt.InvalidTokenError):
        decode_access_token(token)

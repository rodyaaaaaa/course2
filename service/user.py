import hashlib
import hmac
import secrets

from sqlalchemy.exc import IntegrityError

from models import User
from repository import UserRepository


class UserAlreadyExists(Exception):
    pass


class UserNotFound(Exception):
    pass


class IncorrectPassword(Exception):
    pass


def _hash_password(password: str) -> str:
    salt = secrets.token_bytes(16)
    password_hash = hashlib.scrypt(
        password.encode("utf-8"),
        salt=salt,
        n=2**14,
        r=8,
        p=1,
    )
    return f"scrypt${salt.hex()}${password_hash.hex()}"


def _verify_password(password: str, stored_password: str) -> bool:
    scheme, salt_hex, expected_hash = stored_password.split("$")
    if scheme != "scrypt":
        return False

    actual_hash = hashlib.scrypt(
        password.encode("utf-8"),
        salt=bytes.fromhex(salt_hex),
        n=2**14,
        r=8,
        p=1,
    ).hex()
    return hmac.compare_digest(actual_hash, expected_hash)


class UserService:
    def __init__(self, user_repository: UserRepository):
        self.user_repository = user_repository

    def create_user(self, username: str, password: str) -> User:
        if self.user_repository.get_user_by_username(username) is not None:
            raise UserAlreadyExists

        try:
            return self.user_repository.create_user(
                username,
                _hash_password(password),
            )
        except IntegrityError as exc:
            raise UserAlreadyExists from exc

    def login(self, username: str, password: str) -> User:
        user = self.user_repository.get_user_by_username(username)
        if user is None:
            raise UserNotFound
        if not _verify_password(password, user.password):
            raise IncorrectPassword

        return user

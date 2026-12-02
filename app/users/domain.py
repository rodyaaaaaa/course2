from dataclasses import dataclass


@dataclass(slots=True)
class User:
    id: int
    username: str
    password: str | None
    email: str | None
    display_name: str | None
    google_id: str | None
    yandex_id: str | None


class UserAlreadyExists(Exception):
    pass


class UserNotFound(Exception):
    pass


class IncorrectPassword(Exception):
    pass


class OAuthAccountConflict(Exception):
    pass

import logging

import pytest

from app.users.service import (
    IncorrectPassword,
    UserAlreadyExists,
    UserNotFound,
    UserService,
    send_welcome_email,
    send_welcome_email_async,
)


async def test_create_user_persists_a_password_hash(
    mock_user_repository,
    user_factory,
):
    user = user_factory(username="alice")
    mock_user_repository.get_user_by_username.return_value = None
    mock_user_repository.create_user.return_value = user
    service = UserService(mock_user_repository)

    result = await service.create_user("alice", "secret")

    assert result is user
    saved_password = mock_user_repository.create_user.await_args.args[1]
    assert saved_password.startswith("scrypt$")
    assert saved_password != "secret"


async def test_create_user_rejects_existing_username(
    mock_user_repository,
    user_factory,
):
    mock_user_repository.get_user_by_username.return_value = user_factory(
        username="alice"
    )

    with pytest.raises(UserAlreadyExists):
        await UserService(mock_user_repository).create_user("alice", "secret")

    mock_user_repository.create_user.assert_not_awaited()


async def test_login_accepts_correct_password_and_rejects_wrong_password(
    mock_user_repository,
    user_factory,
):
    service = UserService(mock_user_repository)
    mock_user_repository.get_user_by_username.return_value = None
    mock_user_repository.create_user.side_effect = (
        lambda username, password: user_factory(
            username=username,
            password=password,
        )
    )
    user = await service.create_user("alice", "secret")
    mock_user_repository.get_user_by_username.return_value = user

    assert await service.login("alice", "secret") is user
    with pytest.raises(IncorrectPassword):
        await service.login("alice", "wrong")


async def test_login_rejects_unknown_username(mock_user_repository):
    mock_user_repository.get_user_by_username.return_value = None

    with pytest.raises(UserNotFound):
        await UserService(mock_user_repository).login("missing", "secret")


def test_send_welcome_email_waits_and_logs(monkeypatch, caplog):
    delays = []
    monkeypatch.setattr(
        "app.users.service.time.sleep",
        lambda delay: delays.append(delay),
    )
    caplog.set_level(logging.INFO, logger="app.users.service")

    send_welcome_email("alice")

    assert delays == [3]
    assert "Welcome email sent to alice" in caplog.text


async def test_send_welcome_email_async_waits_and_logs(monkeypatch, caplog):
    delays = []

    async def record_sleep(delay):
        delays.append(delay)

    monkeypatch.setattr("app.users.service.asyncio.sleep", record_sleep)
    caplog.set_level(logging.INFO, logger="app.users.service")

    await send_welcome_email_async("alice")

    assert delays == [3]
    assert "Welcome email sent to alice" in caplog.text

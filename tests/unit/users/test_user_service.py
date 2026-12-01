import pytest

from app.users.service import (
    IncorrectPassword,
    UserAlreadyExists,
    UserNotFound,
    UserService,
)


async def test_create_user_persists_a_password_hash(
    mock_user_repository,
    user_factory,
    monkeypatch,
):
    queued_users = []
    user = user_factory(username="alice", email="alice@example.com")
    mock_user_repository.get_user_by_username.return_value = None
    mock_user_repository.get_user_by_email.return_value = None
    mock_user_repository.create_user.return_value = user
    monkeypatch.setattr(
        "app.users.service.send_welcome_email_task.delay",
        queued_users.append,
    )
    service = UserService(mock_user_repository)

    result = await service.create_user("alice", "secret")

    assert result is user
    assert queued_users == ["alice@example.com"]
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


async def test_create_user_rejects_existing_email(
    mock_user_repository,
    user_factory,
):
    mock_user_repository.get_user_by_username.return_value = None
    mock_user_repository.get_user_by_email.return_value = user_factory(
        email="alice@example.com"
    )

    with pytest.raises(UserAlreadyExists):
        await UserService(mock_user_repository).create_user(
            "alice",
            "secret",
            "alice@example.com",
        )

    mock_user_repository.create_user.assert_not_awaited()


async def test_create_user_without_email_does_not_queue_email(
    mock_user_repository,
    user_factory,
    monkeypatch,
):
    queued_addresses = []
    user = user_factory(username="alice", email=None)
    mock_user_repository.get_user_by_username.return_value = None
    mock_user_repository.create_user.return_value = user
    monkeypatch.setattr(
        "app.users.service.send_welcome_email_task.delay",
        queued_addresses.append,
    )

    await UserService(mock_user_repository).create_user("alice", "secret")

    assert queued_addresses == []


async def test_login_accepts_correct_password_and_rejects_wrong_password(
    mock_user_repository,
    user_factory,
):
    service = UserService(mock_user_repository)
    mock_user_repository.get_user_by_username.return_value = None
    mock_user_repository.create_user.side_effect = (
        lambda username, password, email: user_factory(
            username=username,
            password=password,
            email=email,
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

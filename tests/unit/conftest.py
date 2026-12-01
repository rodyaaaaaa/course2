from unittest.mock import AsyncMock

import factory
import pytest

from app.tasks.cache import TaskCache
from app.tasks.models import Tasks
from app.tasks.repository import TaskRepository
from app.users.models import User
from app.users.oauth_provider import OAuthProvider
from app.users.repository import UserRepository
from app.users.service import UserService


class UserFactory(factory.Factory):
    class Meta:
        model = User

    id = factory.Sequence(lambda number: number + 1)
    username = factory.Sequence(lambda number: f"user{number}")
    password = None
    email = factory.Faker("email")
    display_name = factory.Faker("name")
    google_id = None
    yandex_id = None


class TaskFactory(factory.Factory):
    class Meta:
        model = Tasks

    id = factory.Sequence(lambda number: number + 1)
    name = factory.Sequence(lambda number: f"task-{number}")
    category_id = None


@pytest.fixture
def user_factory():
    return UserFactory


@pytest.fixture
def task_factory():
    return TaskFactory


@pytest.fixture
def mock_user_repository():
    return AsyncMock(spec=UserRepository)


@pytest.fixture
def mock_user_service():
    return AsyncMock(spec=UserService)


@pytest.fixture
def mock_task_repository():
    return AsyncMock(spec=TaskRepository)


@pytest.fixture
def mock_task_cache():
    return AsyncMock(spec=TaskCache)


@pytest.fixture
def mock_oauth_provider():
    return AsyncMock(spec=OAuthProvider)


@pytest.fixture(autouse=True)
def disable_celery_dispatch(monkeypatch):
    monkeypatch.setattr(
        "app.users.service.send_welcome_email_task.delay",
        lambda username: None,
    )

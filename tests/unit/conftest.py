from unittest.mock import AsyncMock

import factory
import pytest

from app.tasks.domain import Task
from app.tasks.ports import TaskCachePort, TaskRepositoryPort
from app.users.domain import User as UserEntity
from app.users.oauth_provider import OAuthProvider
from app.users.ports import EmailPublisherPort, UserRepositoryPort
from app.users.service import UserService


class UserFactory(factory.Factory):
    class Meta:
        model = UserEntity

    id = factory.Sequence(lambda number: number + 1)
    username = factory.Sequence(lambda number: f"user{number}")
    password = None
    email = factory.Faker("email")
    display_name = factory.Faker("name")
    google_id = None
    yandex_id = None


class TaskFactory(factory.Factory):
    class Meta:
        model = Task

    id = factory.Sequence(lambda number: number + 1)
    name = factory.Sequence(lambda number: f"task-{number}")
    category_id = None
    assignee = "user"


@pytest.fixture
def user_factory():
    return UserFactory


@pytest.fixture
def task_factory():
    return TaskFactory


@pytest.fixture
def mock_user_repository():
    return AsyncMock(spec=UserRepositoryPort)


@pytest.fixture
def mock_user_service():
    return AsyncMock(spec=UserService)


@pytest.fixture
def mock_task_repository():
    return AsyncMock(spec=TaskRepositoryPort)


@pytest.fixture
def mock_task_cache():
    return AsyncMock(spec=TaskCachePort)


@pytest.fixture
def mock_oauth_provider():
    return AsyncMock(spec=OAuthProvider)


@pytest.fixture
def mock_email_publisher():
    return AsyncMock(spec=EmailPublisherPort)

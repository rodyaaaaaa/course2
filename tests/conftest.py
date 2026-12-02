import os

import pytest

os.environ["SENTRY_DSN"] = ""


@pytest.fixture
def settings():
    from app.settings import settings as app_settings

    return app_settings

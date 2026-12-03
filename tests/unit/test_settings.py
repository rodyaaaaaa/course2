import pytest

from app.settings import Settings


def test_sentry_settings_read_environment_variables(monkeypatch):
    monkeypatch.setenv("SENTRY_DSN", "https://public-key@example.ingest.sentry.io/123")
    monkeypatch.setenv("SENTRY_TRACES_SAMPLE_RATE", "0.25")
    monkeypatch.setenv("SENTRY_ENVIRONMENT", "production")

    settings = Settings()

    assert settings.sentry_dsn == "https://public-key@example.ingest.sentry.io/123"
    assert settings.sentry_traces_sample_rate == 0.25
    assert settings.sentry_environment == "production"


@pytest.mark.parametrize("sample_rate", [-0.1, 1.1])
def test_sentry_sample_rate_must_be_between_zero_and_one(sample_rate):
    with pytest.raises(ValueError, match="SENTRY_TRACES_SAMPLE_RATE"):
        Settings(sentry_traces_sample_rate=sample_rate)

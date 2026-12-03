import json

import pytest

from email_service import consumer as email_consumer
from email_service.consumer import process_message, send_email


class FakeMessage:
    def __init__(self, body, correlation_id):
        self.value = json.dumps(body).encode("utf-8")
        self.key = b"alice@example.com"
        self.headers = (("correlation_id", correlation_id.encode("utf-8")),)


@pytest.mark.parametrize(
    ("should_fail", "expected_status"),
    [(False, "success"), (True, "failed")],
)
async def test_consumer_publishes_result_then_commits_offset(
    monkeypatch,
    should_fail,
    expected_status,
):
    message = FakeMessage(
        {
            "subject": "Welcome",
            "user_email": "alice@example.com",
            "message": "Welcome",
        },
        "correlation-123",
    )
    events = []

    async def fake_send_email(_email_body):
        if should_fail:
            raise RuntimeError("SMTP unavailable")

    monkeypatch.setattr(email_consumer, "send_email", fake_send_email)

    class FakeConsumer:
        async def commit(self):
            events.append("commit")

    class FakeProducer:
        async def send_and_wait(self, topic, **kwargs):
            events.append("publish")
            self.topic = topic
            self.kwargs = kwargs

    producer = FakeProducer()
    await process_message(message, FakeConsumer(), producer)

    result = json.loads(producer.kwargs["value"])
    assert producer.topic == "email.result"
    assert result["status"] == expected_status
    assert result["correlation_id"] == "correlation-123"
    assert producer.kwargs["key"] == message.key
    assert producer.kwargs["headers"] == list(message.headers)
    assert events == ["publish", "commit"]


async def test_send_email_uses_starttls_and_authentication(monkeypatch):
    monkeypatch.setenv("SMTP_HOST", "smtp.example.com")
    monkeypatch.setenv("SMTP_PORT", "587")
    monkeypatch.setenv("SMTP_USERNAME", "sender@example.com")
    monkeypatch.setenv("SMTP_PASSWORD", "app-password")
    monkeypatch.setenv("SMTP_FROM", "sender@example.com")
    monkeypatch.setenv("SMTP_STARTTLS", "true")
    sent_messages = []
    events = []

    class FakeSMTP:
        def __init__(self, host, port, timeout):
            assert (host, port, timeout) == ("smtp.example.com", 587, 15.0)

        def __enter__(self):
            return self

        def __exit__(self, *_args):
            return None

        def ehlo(self):
            events.append("ehlo")

        def starttls(self, context):
            assert context is not None
            events.append("starttls")

        def login(self, username, password):
            assert (username, password) == ("sender@example.com", "app-password")
            events.append("login")

        def send_message(self, message):
            sent_messages.append(message)
            events.append("send")

    monkeypatch.setattr(email_consumer.smtplib, "SMTP", FakeSMTP)

    await send_email(
        {
            "subject": "Welcome",
            "user_email": "alice@example.com",
            "message": "Hello",
        }
    )

    assert events == ["ehlo", "starttls", "ehlo", "login", "send"]
    assert sent_messages[0]["From"] == "sender@example.com"
    assert sent_messages[0]["To"] == "alice@example.com"
    assert sent_messages[0]["Subject"] == "Welcome"
    assert sent_messages[0].get_content() == "Hello\n"


async def test_send_email_requires_smtp_configuration(monkeypatch):
    monkeypatch.delenv("SMTP_HOST", raising=False)
    monkeypatch.delenv("SMTP_FROM", raising=False)

    with pytest.raises(RuntimeError, match="SMTP_HOST and SMTP_FROM"):
        await send_email(
            {
                "subject": "Welcome",
                "user_email": "alice@example.com",
                "message": "Hello",
            }
        )

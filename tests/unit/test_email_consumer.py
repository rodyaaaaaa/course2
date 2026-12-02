import json

import pytest

from email_service.consumer import process_message


class FakeMessage:
    def __init__(self, body, correlation_id):
        self.value = json.dumps(body).encode("utf-8")
        self.key = b"alice@example.com"
        self.headers = (("correlation_id", correlation_id.encode("utf-8")),)


@pytest.mark.parametrize(
    ("subject", "expected_status"),
    [("Welcome", "success"), ("Error sending", "failed")],
)
async def test_consumer_publishes_result_then_commits_offset(
    subject,
    expected_status,
):
    message = FakeMessage(
        {
            "subject": subject,
            "user_email": "alice@example.com",
            "message": "Welcome",
        },
        "correlation-123",
    )
    events = []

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

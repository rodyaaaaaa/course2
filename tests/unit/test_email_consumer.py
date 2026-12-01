import json

import aio_pika
import pytest

from email_service.consumer import process_message


class FakeMessage:
    def __init__(self, body, correlation_id):
        self.body = json.dumps(body).encode("utf-8")
        self.correlation_id = correlation_id
        self.acknowledged = False

    def process(self):
        return self

    async def __aenter__(self):
        return self

    async def __aexit__(self, exc_type, exc_value, traceback):
        self.acknowledged = exc_type is None


class FakeExchange:
    def __init__(self):
        self.published = []

    async def publish(self, message, routing_key):
        self.published.append((message, routing_key))


@pytest.mark.parametrize(
    ("subject", "expected_status"),
    [("Welcome", "success"), ("Error sending", "failed")],
)
async def test_consumer_publishes_correlated_callback_and_acknowledges_message(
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
    exchange = FakeExchange()

    await process_message(message, exchange)

    callback, routing_key = exchange.published[0]
    result = json.loads(callback.body)
    assert routing_key == "callback"
    assert result["status"] == expected_status
    assert result["correlation_id"] == "correlation-123"
    assert callback.correlation_id == "correlation-123"
    assert callback.delivery_mode == aio_pika.DeliveryMode.PERSISTENT
    assert message.acknowledged

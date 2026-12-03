import json
from unittest.mock import AsyncMock
from uuid import UUID

from app.schemas.email import EmailBody
from app.users.email_publisher import EmailPublisher


async def test_publish_sends_keyed_json_with_correlation_id():
    producer = AsyncMock()
    publisher = EmailPublisher(producer)
    email_body = EmailBody(
        subject="Welcome",
        user_email="alice@example.com",
        message="Hello",
    )

    correlation_id = await publisher.publish(
        subject=email_body.subject,
        user_email=email_body.user_email,
        message=email_body.message,
    )

    UUID(correlation_id)
    producer.send_and_wait.assert_awaited_once()
    topic = producer.send_and_wait.await_args.args[0]
    kwargs = producer.send_and_wait.await_args.kwargs
    assert topic == "email.send"
    assert json.loads(kwargs["value"]) == email_body.model_dump()
    assert kwargs["key"] == b"alice@example.com"
    assert kwargs["headers"] == [("correlation_id", correlation_id.encode("utf-8"))]

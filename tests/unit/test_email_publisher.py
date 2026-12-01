import json
from unittest.mock import AsyncMock
from uuid import UUID

import aio_pika

from app.schemas.email import EmailBody
from app.users.email_publisher import EmailPublisher


async def test_connect_declares_durable_direct_exchange_and_binding(monkeypatch):
    queue = AsyncMock()
    exchange = AsyncMock()
    channel = AsyncMock()
    channel.declare_exchange.return_value = exchange
    channel.declare_queue.return_value = queue
    connection = AsyncMock()
    connection.channel.return_value = channel
    connect_robust = AsyncMock(return_value=connection)
    monkeypatch.setattr(
        "app.users.email_publisher.aio_pika.connect_robust",
        connect_robust,
    )

    await EmailPublisher.connect("amqp://guest:guest@localhost/")

    connect_robust.assert_awaited_once_with("amqp://guest:guest@localhost/")
    channel.declare_exchange.assert_awaited_once_with(
        "email_exchange",
        aio_pika.ExchangeType.DIRECT,
        durable=True,
    )
    channel.declare_queue.assert_awaited_once_with(
        "email_queue",
        durable=True,
    )
    queue.bind.assert_awaited_once_with(exchange, routing_key="send_email")


async def test_publish_sends_persistent_json_with_correlation_id():
    exchange = AsyncMock()
    publisher = EmailPublisher(AsyncMock(), exchange)
    email_body = EmailBody(
        subject="Welcome",
        user_email="alice@example.com",
        message="Hello",
    )

    correlation_id = await publisher.publish(email_body)

    UUID(correlation_id)
    message = exchange.publish.await_args.args[0]
    assert exchange.publish.await_args.kwargs == {"routing_key": "send_email"}
    assert message.correlation_id == correlation_id
    assert message.content_type == "application/json"
    assert message.delivery_mode == aio_pika.DeliveryMode.PERSISTENT
    assert json.loads(message.body) == email_body.model_dump()

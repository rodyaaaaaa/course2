import asyncio
import json
import os
from typing import Any

import aio_pika
from dotenv import load_dotenv

load_dotenv()


async def send_email(email_body: dict[str, Any]) -> None:
    print(
        f"Sending email to {email_body['user_email']} "
        f"with subject {email_body['subject']}",
        flush=True,
    )
    if "error" in email_body["subject"].lower():
        raise RuntimeError("Failed to send email")


async def process_message(
    message: aio_pika.IncomingMessage,
    exchange: aio_pika.abc.AbstractExchange,
) -> None:
    async with message.process():
        email_body = json.loads(message.body)
        try:
            await send_email(email_body)
            result = {"status": "success"}
        except Exception as exc:
            result = {"status": "failed", "reason": str(exc)}
        result["correlation_id"] = message.correlation_id

        await exchange.publish(
            aio_pika.Message(
                body=json.dumps(result).encode("utf-8"),
                content_type="application/json",
                delivery_mode=aio_pika.DeliveryMode.PERSISTENT,
                correlation_id=message.correlation_id,
            ),
            routing_key="callback",
        )


async def main() -> None:
    rabbitmq_url = os.getenv(
        "RABBITMQ_URL",
        "amqp://guest:guest@localhost/",
    )
    connection = await aio_pika.connect_robust(rabbitmq_url)
    try:
        channel = await connection.channel()
        await channel.set_qos(prefetch_count=10)
        exchange = await channel.declare_exchange(
            "email_exchange",
            aio_pika.ExchangeType.DIRECT,
            durable=True,
        )
        queue = await channel.declare_queue("email_queue", durable=True)
        await queue.bind(exchange, routing_key="send_email")
        callback_queue = await channel.declare_queue(
            "callback_queue",
            durable=True,
        )
        await callback_queue.bind(exchange, routing_key="callback")

        async def on_message(message: aio_pika.IncomingMessage) -> None:
            await process_message(message, exchange)

        await queue.consume(on_message)
        await asyncio.Future()
    finally:
        await connection.close()


if __name__ == "__main__":
    asyncio.run(main())

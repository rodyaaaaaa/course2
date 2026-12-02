import asyncio
import json
import os
from typing import Any

from aiokafka import AIOKafkaConsumer, AIOKafkaProducer
from aiokafka.structs import ConsumerRecord
from dotenv import load_dotenv

from app.kafka_topics import ensure_email_topics

load_dotenv()


async def send_email(email_body: dict[str, Any]) -> None:
    print(
        f"Sending email to {email_body['user_email']} " f"with subject {email_body['subject']}",
        flush=True,
    )
    if "error" in email_body["subject"].lower():
        raise RuntimeError("Failed to send email")


async def process_message(
    message: ConsumerRecord,
    consumer: AIOKafkaConsumer,
    producer: AIOKafkaProducer,
) -> None:
    email_body = json.loads(message.value)
    correlation_id = next(
        (
            value.decode("utf-8")
            for name, value in (message.headers or [])
            if name == "correlation_id"
        ),
        None,
    )
    try:
        await send_email(email_body)
        result = {"status": "success"}
    except Exception as exc:
        result = {"status": "failed", "reason": str(exc)}
    result["correlation_id"] = correlation_id

    await producer.send_and_wait(
        "email.result",
        value=json.dumps(result).encode("utf-8"),
        key=message.key,
        headers=list(message.headers or []),
    )
    await consumer.commit()


async def main() -> None:
    bootstrap_servers = os.getenv(
        "KAFKA_BOOTSTRAP_SERVERS",
        "localhost:29092",
    )
    await ensure_email_topics(bootstrap_servers)
    consumer = AIOKafkaConsumer(
        "email.send",
        bootstrap_servers=bootstrap_servers,
        group_id="email-service",
        enable_auto_commit=False,
        auto_offset_reset="earliest",
    )
    producer = AIOKafkaProducer(bootstrap_servers=bootstrap_servers)
    await consumer.start()
    try:
        await producer.start()
        try:
            async for message in consumer:
                await process_message(message, consumer, producer)
        finally:
            await producer.stop()
    finally:
        await consumer.stop()


if __name__ == "__main__":
    asyncio.run(main())

import asyncio
import json
import logging
import os
import smtplib
import ssl
from dataclasses import dataclass
from email.message import EmailMessage
from typing import Any

from aiokafka import AIOKafkaConsumer, AIOKafkaProducer
from aiokafka.structs import ConsumerRecord
from dotenv import load_dotenv

from app.kafka_topics import ensure_email_topics

load_dotenv()

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class SMTPSettings:
    host: str
    port: int
    username: str
    password: str
    sender: str
    use_ssl: bool
    starttls: bool
    timeout: float


def _read_bool(name: str, default: bool) -> bool:
    value = os.getenv(name)
    if value is None:
        return default
    normalized = value.strip().lower()
    if normalized in {"1", "true", "yes", "on"}:
        return True
    if normalized in {"0", "false", "no", "off"}:
        return False
    raise ValueError(f"{name} must be a boolean")


def _smtp_settings() -> SMTPSettings:
    host = os.getenv("SMTP_HOST", "").strip()
    sender = os.getenv("SMTP_FROM", "").strip()
    if not host or not sender:
        raise RuntimeError("SMTP_HOST and SMTP_FROM must be configured")

    username = os.getenv("SMTP_USERNAME", "").strip()
    password = os.getenv("SMTP_PASSWORD", "")
    if bool(username) != bool(password):
        raise RuntimeError("SMTP_USERNAME and SMTP_PASSWORD must be set together")

    use_ssl = _read_bool("SMTP_USE_SSL", False)
    starttls = _read_bool("SMTP_STARTTLS", not use_ssl)
    if use_ssl and starttls:
        raise RuntimeError("Use either SMTP SSL or STARTTLS, not both")

    try:
        port = int(os.getenv("SMTP_PORT", "587"))
        timeout = float(os.getenv("SMTP_TIMEOUT_SECONDS", "15"))
    except ValueError:
        raise RuntimeError("SMTP_PORT and SMTP_TIMEOUT_SECONDS must be numeric") from None
    if not 1 <= port <= 65535 or timeout <= 0:
        raise RuntimeError("SMTP_PORT and SMTP_TIMEOUT_SECONDS must be positive valid values")

    return SMTPSettings(
        host=host,
        port=port,
        username=username,
        password=password,
        sender=sender,
        use_ssl=use_ssl,
        starttls=starttls,
        timeout=timeout,
    )


def _send_email_sync(email_body: dict[str, Any], config: SMTPSettings) -> None:
    message = EmailMessage()
    message["Subject"] = email_body["subject"]
    message["From"] = config.sender
    message["To"] = email_body["user_email"]
    message.set_content(email_body["message"])

    if config.use_ssl:
        with smtplib.SMTP_SSL(
            config.host,
            config.port,
            timeout=config.timeout,
            context=ssl.create_default_context(),
        ) as server:
            if config.username:
                server.login(config.username, config.password)
            server.send_message(message)
        return

    with smtplib.SMTP(config.host, config.port, timeout=config.timeout) as server:
        server.ehlo()
        if config.starttls:
            server.starttls(context=ssl.create_default_context())
            server.ehlo()
        if config.username:
            server.login(config.username, config.password)
        server.send_message(message)


async def send_email(email_body: dict[str, Any]) -> None:
    await asyncio.to_thread(_send_email_sync, email_body, _smtp_settings())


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
        logger.info("Email delivered (correlation_id=%s)", correlation_id)
    except Exception as exc:
        result = {"status": "failed", "reason": str(exc)}
        logger.exception("Email delivery failed (correlation_id=%s)", correlation_id)
    result["correlation_id"] = correlation_id

    await producer.send_and_wait(
        "email.result",
        value=json.dumps(result).encode("utf-8"),
        key=message.key,
        headers=list(message.headers or []),
    )
    await consumer.commit()


async def main() -> None:
    _smtp_settings()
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
    logging.basicConfig(level=logging.INFO)
    asyncio.run(main())

from uuid import uuid4

import aio_pika

from app.schemas.email import EmailBody


class EmailPublisher:
    def __init__(
        self,
        connection: aio_pika.abc.AbstractRobustConnection,
        exchange: aio_pika.abc.AbstractExchange,
    ):
        self.connection = connection
        self.exchange = exchange

    @classmethod
    async def connect(cls, rabbitmq_url: str) -> "EmailPublisher":
        connection = await aio_pika.connect_robust(rabbitmq_url)
        try:
            channel = await connection.channel()
            exchange = await channel.declare_exchange(
                "email_exchange",
                aio_pika.ExchangeType.DIRECT,
                durable=True,
            )
            queue = await channel.declare_queue("email_queue", durable=True)
            await queue.bind(exchange, routing_key="send_email")
        except Exception:
            await connection.close()
            raise
        return cls(connection, exchange)

    async def publish(self, email_body: EmailBody) -> str:
        correlation_id = str(uuid4())
        message = aio_pika.Message(
            body=email_body.model_dump_json().encode("utf-8"),
            content_type="application/json",
            delivery_mode=aio_pika.DeliveryMode.PERSISTENT,
            correlation_id=correlation_id,
        )
        await self.exchange.publish(message, routing_key="send_email")
        return correlation_id

    async def close(self) -> None:
        await self.connection.close()

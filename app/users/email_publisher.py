from uuid import uuid4

from aiokafka import AIOKafkaProducer

from app.schemas.email import EmailBody


class EmailPublisher:
    def __init__(self, producer: AIOKafkaProducer):
        self.producer = producer

    async def publish(self, email_body: EmailBody) -> str:
        correlation_id = str(uuid4())
        await self.producer.send_and_wait(
            "email.send",
            value=email_body.model_dump_json().encode("utf-8"),
            key=email_body.user_email.encode("utf-8"),
            headers=[("correlation_id", correlation_id.encode("utf-8"))],
        )
        return correlation_id

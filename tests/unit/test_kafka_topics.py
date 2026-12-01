from unittest.mock import AsyncMock

from app.kafka_topics import ensure_email_topics


async def test_ensure_email_topics_creates_missing_topics(monkeypatch):
    admin = AsyncMock()
    admin.list_topics.return_value = {"email.send"}
    monkeypatch.setattr(
        "app.kafka_topics.AIOKafkaAdminClient",
        lambda **kwargs: admin,
    )

    await ensure_email_topics("localhost:29092")

    admin.start.assert_awaited_once()
    admin.create_topics.assert_awaited_once()
    assert admin.create_topics.await_args.args[0][0].name == "email.result"
    new_topic = admin.create_topics.await_args.args[0][0]
    assert new_topic.num_partitions == 3
    assert new_topic.replication_factor == 1
    admin.close.assert_awaited_once()

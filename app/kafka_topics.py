from aiokafka.admin import AIOKafkaAdminClient, NewTopic
from aiokafka.errors import TopicAlreadyExistsError

EMAIL_TOPICS = ("email.send", "email.result")


async def ensure_email_topics(bootstrap_servers: str) -> None:
    admin = AIOKafkaAdminClient(bootstrap_servers=bootstrap_servers)
    await admin.start()
    try:
        existing_topics = await admin.list_topics()
        for topic_name in EMAIL_TOPICS:
            if topic_name in existing_topics:
                continue
            try:
                await admin.create_topics(
                    [
                        NewTopic(
                            name=topic_name,
                            num_partitions=3,
                            replication_factor=1,
                        )
                    ]
                )
            except TopicAlreadyExistsError:
                pass
    finally:
        await admin.close()

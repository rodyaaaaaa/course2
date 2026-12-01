from celery import Celery

from app.settings import settings

app = Celery(
    "handlers",
    broker=settings.celery_broker_url,
    backend=settings.celery_result_backend_url,
    include=["app.users.tasks"],
)
app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone=settings.celery_timezone,
    enable_utc=True,
    task_track_started=True,
    task_send_sent_event=True,
    worker_send_task_events=True,
)

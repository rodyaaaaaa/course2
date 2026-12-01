import logging
import time

from celery_app import app

logger = logging.getLogger(__name__)


@app.task(name="app.users.send_welcome_email")
def send_welcome_email_task(email: str) -> None:
    time.sleep(3)
    logger.info("Welcome email sent to %s", email)

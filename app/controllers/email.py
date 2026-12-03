from typing import Annotated

from fastapi import APIRouter, Depends, status

from app.dependencies.email import get_email_publisher
from app.schemas.email import EmailBody
from app.users.ports import EmailPublisherPort

router = APIRouter(tags=["email"])


@router.post("/send-email/", status_code=status.HTTP_202_ACCEPTED)
async def send_email(
    email_body: EmailBody,
    email_publisher: Annotated[
        EmailPublisherPort,
        Depends(get_email_publisher),
    ],
) -> dict[str, str]:
    correlation_id = await email_publisher.publish(
        subject=email_body.subject,
        user_email=email_body.user_email,
        message=email_body.message,
    )
    return {"status": "queued", "correlation_id": correlation_id}

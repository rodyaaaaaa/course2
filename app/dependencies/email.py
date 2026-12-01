from fastapi import Request

from app.users.email_publisher import EmailPublisher


def get_email_publisher(request: Request) -> EmailPublisher:
    return request.app.state.email_publisher

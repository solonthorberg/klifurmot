import logging

import httpx
from django.conf import settings

logger = logging.getLogger(__name__)


class EmailSendError(Exception):
    pass


def send_email_via_resend(to: str, subject: str, body: str) -> None:
    try:
        response = httpx.post(
            "https://api.resend.com/emails",
            headers={"Authorization": f"Bearer {settings.RESEND_API_KEY}"},
            json={
                "from": settings.DEFAULT_FROM_EMAIL,
                "to": [to],
                "subject": subject,
                "text": body,
            },
            timeout=10,
        )
    except httpx.HTTPError as e:
        raise EmailSendError(f"Could not reach Resend: {e}") from e

    if response.status_code not in (200, 201):
        logger.error(f"Resend API error: {response.status_code} {response.text}")
        raise EmailSendError(f"Failed to send email: {response.status_code}")

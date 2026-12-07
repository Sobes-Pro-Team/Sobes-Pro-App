import logging
from email.message import EmailMessage

import aiosmtplib

from app.core.config import Settings


logger = logging.getLogger(__name__)


class SmtpEmailSender:
    def __init__(self, settings: Settings) -> None:
        self._settings = settings

    async def send(
        self,
        to: str,
        subject: str,
        text: str,
        html: str | None = None,
    ) -> None:
        message = EmailMessage()
        message["From"] = (
            f"{self._settings.email_from_name} <{self._settings.email_from}>"
        )
        message["To"] = to
        message["Subject"] = subject
        message.set_content(text)
        if html:
            message.add_alternative(html, subtype="html")

        try:
            await aiosmtplib.send(
                message,
                hostname=self._settings.smtp_host,
                port=self._settings.smtp_port,
                username=self._settings.smtp_user or None,
                password=self._settings.smtp_password or None,
                start_tls=self._settings.smtp_start_tls,
                use_tls=self._settings.smtp_use_tls,
                timeout=self._settings.email_timeout_seconds,
            )
        except Exception:
            logger.exception("SMTP email delivery failed")

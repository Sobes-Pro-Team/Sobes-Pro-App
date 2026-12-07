import logging


logger = logging.getLogger(__name__)


class ConsoleEmailSender:
    async def send(
        self,
        to: str,
        subject: str,
        text: str,
        html: str | None = None,
    ) -> None:
        logger.info(
            "EMAIL (console) to=%s subject=%s\n%s",
            to,
            subject,
            text,
        )

from app.core.config import Settings
from app.modules.email.base import EmailSender
from app.modules.email.console import ConsoleEmailSender
from app.modules.email.smtp import SmtpEmailSender


def get_email_sender(settings: Settings) -> EmailSender:
    if settings.email_backend == "smtp":
        return SmtpEmailSender(settings)
    return ConsoleEmailSender()

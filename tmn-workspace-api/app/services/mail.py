from __future__ import annotations

import logging
import smtplib
from email.message import EmailMessage
from typing import Protocol

from app.config import settings

logger = logging.getLogger("tmn")


class MailSender(Protocol):
    def send(self, to: str, subject: str, body: str) -> None:
        ...


class ConsoleMailSender:
    def send(self, to: str, subject: str, body: str) -> None:
        # Delivery channel for local/dev, not application logs.
        print("--- TMN mail ---")
        print("to: {0}".format(to))
        print("subject: {0}".format(subject))
        print(body)
        print("--- end mail ---")
        logger.info("mail sent via console")


class NoOpMailSender:
    def send(self, to: str, subject: str, body: str) -> None:
        logger.info("mail skipped (test mode)")


class SmtpMailSender:
    def send(self, to: str, subject: str, body: str) -> None:
        msg = EmailMessage()
        msg["From"] = settings.smtp_from or settings.smtp_user
        msg["To"] = to
        msg["Subject"] = subject
        msg.set_content(body)
        with smtplib.SMTP(settings.smtp_host, settings.smtp_port, timeout=10) as smtp:
            smtp.starttls()
            if settings.smtp_user:
                smtp.login(settings.smtp_user, settings.smtp_password)
            smtp.send_message(msg)
        logger.info("mail sent via smtp")


def get_mail_sender() -> MailSender:
    if settings.test_mode:
        return NoOpMailSender()
    if settings.smtp_host:
        return SmtpMailSender()
    return ConsoleMailSender()

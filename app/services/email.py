"""ADAPTER pattern.

The rest of the application only knows the EmailGateway interface. SmtpEmailAdapter
adapts Python's smtplib to that interface, so tests can replace it with a mock.
"""
import logging
import smtplib
from abc import ABC, abstractmethod
from email.message import EmailMessage

logger = logging.getLogger("jobportal.email")


class EmailGateway(ABC):
    @abstractmethod
    def deliver(self, to: str, subject: str, body: str) -> None:
        """Send one email."""


class SmtpEmailAdapter(EmailGateway):
    def __init__(self, host: str, port: int, sender: str, user: str = "", password: str = ""):
        self.host = host
        self.port = port
        self.sender = sender
        self.user = user
        self.password = password

    def deliver(self, to: str, subject: str, body: str) -> None:
        message = EmailMessage()
        message["From"] = self.sender
        message["To"] = to
        message["Subject"] = subject
        message.set_content(body)
        with smtplib.SMTP(self.host, self.port, timeout=10) as server:
            if self.user:
                server.starttls()
                server.login(self.user, self.password)
            server.send_message(message)


class ConsoleEmailAdapter(EmailGateway):
    """Used when no mail server is configured: prints the email in the terminal."""

    def deliver(self, to: str, subject: str, body: str) -> None:
        logger.info("EMAIL to=%s subject=%s body=%s", to, subject, body)

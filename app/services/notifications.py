"""FACTORY METHOD pattern.

NotificationCreator.notify() does the common work. Each subclass decides which
NotificationSender to create in create_sender().
"""
from abc import ABC, abstractmethod

from app.models import Notification, User
from app.services.email import EmailGateway


class NotificationSender(ABC):
    @abstractmethod
    def send(self, user: User, message: str) -> None:
        """Send a message to a user through one channel."""


class InAppSender(NotificationSender):
    def __init__(self, repository):
        self.repository = repository

    def send(self, user: User, message: str) -> None:
        self.repository.save(Notification(user_id=user.id, message=message, channel="in_app"))


class EmailSender(NotificationSender):
    subject = "Job Portal update"

    def __init__(self, gateway: EmailGateway):
        self.gateway = gateway

    def send(self, user: User, message: str) -> None:
        self.gateway.deliver(user.email, self.subject, message)


class NotificationCreator(ABC):
    @abstractmethod
    def create_sender(self) -> NotificationSender:
        """The factory method."""

    def notify(self, user: User, message: str) -> None:
        self.create_sender().send(user, message)


class InAppCreator(NotificationCreator):
    def __init__(self, repository):
        self.repository = repository

    def create_sender(self) -> NotificationSender:
        return InAppSender(self.repository)


class EmailCreator(NotificationCreator):
    def __init__(self, gateway: EmailGateway):
        self.gateway = gateway

    def create_sender(self) -> NotificationSender:
        return EmailSender(self.gateway)

"""OBSERVER pattern.

ApplicationService announces every status change. Each observer reacts in its own
way, and a new reaction can be added without changing the service.
"""
import logging
from abc import ABC, abstractmethod

from app.models import Application, ApplicationStatus
from app.services.notifications import NotificationCreator

logger = logging.getLogger("jobportal.activity")


class ApplicationObserver(ABC):
    @abstractmethod
    def on_status_changed(self, application: Application, detail: str = "") -> None:
        """Called after a status change has been saved."""


class SeekerNotifier(ApplicationObserver):
    MESSAGES = {
        ApplicationStatus.APPLIED: "Your application for {job} at {company} was received.",
        ApplicationStatus.SHORTLISTED: "You were shortlisted for {job} at {company}.",
        ApplicationStatus.INTERVIEW: "Your application for {job} at {company} is at the interview stage.",
        ApplicationStatus.HIRED: "Congratulations! You were hired for {job} at {company}.",
        ApplicationStatus.REJECTED: "Your application for {job} at {company} was not successful.",
        ApplicationStatus.WITHDRAWN: "You withdrew your application for {job} at {company}.",
    }

    def __init__(self, creators: list[NotificationCreator]):
        self.creators = creators

    def on_status_changed(self, application: Application, detail: str = "") -> None:
        message = self.MESSAGES[ApplicationStatus(application.status)].format(
            job=application.job.title, company=application.job.company.name
        )
        if detail:
            message = f"{message} {detail}"
        for creator in self.creators:
            try:
                creator.notify(application.seeker, message)
            except Exception:  # a failed channel must not stop the others
                logger.exception("Could not send a notification for application %s", application.id)


class ActivityLogger(ApplicationObserver):
    def on_status_changed(self, application: Application, detail: str = "") -> None:
        logger.info("Application %s is now %s", application.id, application.status)

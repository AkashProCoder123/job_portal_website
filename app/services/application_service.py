"""Rules for applying and moving applications through the hiring stages."""
import logging
from datetime import datetime

from app.errors import (DuplicateApplication, InvalidInput, InvalidStatusChange, NotFound,
                        PermissionDenied)
from app.models import Application, ApplicationStatus as Status, Interview, Role, User

logger = logging.getLogger("jobportal.applications")

# Any move that is not listed here is refused. Hired, rejected and withdrawn are final.
ALLOWED_MOVES = {
    Status.APPLIED: {Status.SHORTLISTED, Status.REJECTED, Status.WITHDRAWN},
    Status.SHORTLISTED: {Status.INTERVIEW, Status.REJECTED, Status.WITHDRAWN},
    Status.INTERVIEW: {Status.HIRED, Status.REJECTED, Status.WITHDRAWN},
    Status.HIRED: set(),
    Status.REJECTED: set(),
    Status.WITHDRAWN: set(),
}


def is_applicant(user: User, application: Application) -> bool:
    return user.role == Role.MEMBER and application.seeker_id == user.id


def is_job_poster(user: User, application: Application) -> bool:
    return user.role == Role.MEMBER and user.company_id == application.job.company_id


def allowed_moves_for(user: User, application: Application) -> list[Status]:
    """The statuses this user may move the application to, in a stable order."""
    moves = ALLOWED_MOVES[Status(application.status)]
    if is_applicant(user, application):
        moves = moves & {Status.WITHDRAWN}
    elif is_job_poster(user, application):
        moves = moves - {Status.WITHDRAWN}
    else:
        moves = set()
    return [status for status in Status if status in moves]


class ApplicationService:
    def __init__(self, repo, observers, jobs=None, users=None, storage=None):
        self.repo = repo
        self.observers = observers
        self.jobs = jobs
        self.users = users
        self.storage = storage

    def apply(self, job_id: int, seeker_id: int, cover_letter: str = "") -> Application:
        if self.repo.exists(job_id, seeker_id):
            raise DuplicateApplication()
        job = self.jobs.get(job_id)
        if job is None or not job.accepts_applications():
            raise NotFound("This job is not open for applications.")
        if any(member.id == seeker_id for member in job.company.members):
            raise PermissionDenied("You cannot apply for your own job.")
        profile = self.users.get_profile(seeker_id)
        if profile is None or not profile.resume_path:
            raise InvalidInput("Upload your resume on the profile page before applying.")
        # The application keeps its own copy, so replacing the resume later changes nothing.
        resume_copy = self.storage.copy(profile.resume_path)
        application = Application(
            job_id=job_id, seeker_id=seeker_id, cover_letter=cover_letter.strip(),
            resume_path=resume_copy, status=Status.APPLIED,
        )
        try:
            application = self.repo.add(application)
        except Exception:
            self.storage.delete(resume_copy)
            raise
        # Load the related rows the observers need.
        application.job = job
        application.seeker = self.users.get(seeker_id)
        self._announce(application)
        return application

    def get_for(self, application_id: int, user: User) -> Application:
        """Return the application only to its applicant or the person who posted the job."""
        application = self.repo.get(application_id)
        if application is None:
            raise NotFound("Application not found.")
        if not (is_applicant(user, application) or is_job_poster(user, application)):
            raise PermissionDenied()
        return application

    def change_status(self, application_id: int, new_status: Status, user: User) -> Application:
        application = self.get_for(application_id, user)
        current = Status(application.status)
        if new_status not in ALLOWED_MOVES[current]:
            raise InvalidStatusChange(
                f"An application cannot move from {current.value} to {new_status.value}."
            )
        if new_status not in allowed_moves_for(user, application):
            raise PermissionDenied()
        application.status = new_status
        self.repo.save(application)
        self._announce(application)
        return application

    def schedule_interview(self, application_id: int, user: User, scheduled_at: datetime,
                           mode: str, place_or_link: str, note: str = "") -> Interview:
        application = self.get_for(application_id, user)
        if not is_job_poster(user, application):
            raise PermissionDenied()
        if application.status not in (Status.SHORTLISTED, Status.INTERVIEW):
            raise InvalidStatusChange("Shortlist the applicant before scheduling an interview.")
        if scheduled_at <= datetime.now():
            raise InvalidInput("The interview time must be in the future.")
        application.status = Status.INTERVIEW
        interview = self.repo.add_interview(application, Interview(
            scheduled_at=scheduled_at, mode=mode,
            place_or_link=place_or_link.strip(), note=note.strip(),
        ))
        self._announce(
            application,
            f"Interview on {scheduled_at:%d %b %Y at %H:%M}: {place_or_link.strip()}",
        )
        return interview

    def _announce(self, application: Application, detail: str = "") -> None:
        for observer in self.observers:
            try:
                observer.on_status_changed(application, detail)
            except Exception:  # the saved status change must survive any observer failure
                logger.exception("Observer %s failed", type(observer).__name__)

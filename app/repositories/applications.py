from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError

from app.errors import DuplicateApplication
from app.models import Application, ApplicationStatus, Interview
from app.repositories.base import Repository


class ApplicationRepository(Repository):
    def get(self, application_id: int) -> Application | None:
        return self.session.get(Application, application_id)

    def exists(self, job_id: int, seeker_id: int) -> bool:
        return self.find(job_id, seeker_id) is not None

    def find(self, job_id: int, seeker_id: int) -> Application | None:
        query = select(Application).where(
            Application.job_id == job_id, Application.seeker_id == seeker_id
        )
        return self.session.scalar(query)

    def add(self, application: Application) -> Application:
        try:
            return self.save(application)
        except IntegrityError as error:  # two requests applied at the same moment
            raise DuplicateApplication() from error

    def add_interview(self, application: Application, interview: Interview) -> Interview:
        """Save the interview together with any status change on the application."""
        application.interviews.append(interview)
        self.save(application)
        return interview

    def for_seeker(self, seeker_id: int) -> list[Application]:
        query = (
            select(Application)
            .where(Application.seeker_id == seeker_id)
            .order_by(Application.id.desc())
        )
        return list(self.session.scalars(query))

    def for_job(self, job_id: int) -> list[Application]:
        query = select(Application).where(Application.job_id == job_id).order_by(Application.id)
        return list(self.session.scalars(query))

    def count(self, status: ApplicationStatus | None = None) -> int:
        query = select(func.count()).select_from(Application)
        if status:
            query = query.where(Application.status == status)
        return self.session.scalar(query)

from datetime import date

from sqlalchemy import func, or_, select
from sqlalchemy.orm import contains_eager

from app.models import Company, CompanyStatus, Job, JobStatus, SavedJob, User
from app.repositories.base import Repository


class JobRepository(Repository):
    def get(self, job_id: int) -> Job | None:
        return self.session.get(Job, job_id)

    def find_open(self, keyword="", location="", job_type="", min_salary=None) -> list[Job]:
        """Open, visible jobs that match every filter given."""
        query = (
            select(Job)
            .join(Job.company)
            .options(contains_eager(Job.company))
            .where(
                Job.status == JobStatus.OPEN,
                Job.is_hidden.is_(False),
                Job.deadline >= date.today(),
                Company.status == CompanyStatus.APPROVED,
                Company.members.any(User.is_active.is_(True)),
            )
        )
        if keyword:
            query = query.where(
                or_(*(
                    column.icontains(keyword, autoescape=True)
                    for column in (Job.title, Job.description, Job.skills, Company.name)
                ))
            )
        if location:
            query = query.where(Job.location.icontains(location, autoescape=True))
        if job_type:
            query = query.where(Job.type == job_type)
        if min_salary:
            query = query.where(Job.salary >= min_salary)
        return list(self.session.scalars(query))

    def for_company(self, company_id: int) -> list[Job]:
        query = select(Job).where(Job.company_id == company_id).order_by(Job.id.desc())
        return list(self.session.scalars(query))

    def list_all(self) -> list[Job]:
        return list(self.session.scalars(select(Job).order_by(Job.id.desc())))

    def get_saved(self, seeker_id: int, job_id: int) -> SavedJob | None:
        return self.session.get(SavedJob, (seeker_id, job_id))

    def saved_by(self, seeker_id: int) -> list[SavedJob]:
        query = (
            select(SavedJob)
            .where(SavedJob.seeker_id == seeker_id)
            .order_by(SavedJob.saved_at.desc())
        )
        return list(self.session.scalars(query))

    def remove_saved(self, saved: SavedJob) -> None:
        self.session.delete(saved)
        self.session.commit()

    def count(self) -> int:
        return self.session.scalar(select(func.count()).select_from(Job))

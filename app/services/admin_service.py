"""Actions only the administrator can take."""
import logging

from app.errors import NotFound, PermissionDenied
from app.models import ApplicationStatus, Company, CompanyStatus, Job, Role, User

logger = logging.getLogger("jobportal.admin")


class AdminService:
    def __init__(self, users, companies, jobs, applications, creators):
        self.users = users
        self.companies = companies
        self.jobs = jobs
        self.applications = applications
        self.creators = creators

    def set_company_status(self, company_id: int, status: CompanyStatus) -> Company:
        company = self.companies.get(company_id)
        if company is None:
            raise NotFound("Company not found.")
        company.status = status
        self.companies.save(company)
        for member in company.members:
            for creator in self.creators:
                try:
                    creator.notify(member, f"Your company {company.name} was {status.value}.")
                except Exception:
                    logger.exception("Could not notify user %s", member.id)
        return company

    def set_user_active(self, user_id: int, is_active: bool) -> User:
        user = self.users.get(user_id)
        if user is None:
            raise NotFound("User not found.")
        if user.role == Role.ADMIN:
            raise PermissionDenied("Administrator accounts cannot be blocked here.")
        user.is_active = is_active
        return self.users.save(user)

    def hide_job(self, job_id: int) -> Job:
        job = self.jobs.get(job_id)
        if job is None:
            raise NotFound("Job not found.")
        job.is_hidden = True
        return self.jobs.save(job)

    def report(self) -> dict[str, int]:
        return {
            "users": self.users.count(),
            "jobs": self.jobs.count(),
            "applications": self.applications.count(),
            "hires": self.applications.count(ApplicationStatus.HIRED),
        }

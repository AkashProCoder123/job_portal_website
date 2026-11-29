"""All database queries live here, so services can be tested with mock repositories."""
from app.repositories.applications import ApplicationRepository
from app.repositories.companies import CompanyRepository
from app.repositories.jobs import JobRepository
from app.repositories.notifications import NotificationRepository
from app.repositories.users import UserRepository

__all__ = [
    "ApplicationRepository", "CompanyRepository", "JobRepository",
    "NotificationRepository", "UserRepository",
]

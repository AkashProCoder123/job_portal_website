"""The eight database tables."""
from app.models.application import Application, ApplicationStatus, Interview, InterviewMode
from app.models.company import Company, CompanyStatus
from app.models.job import Job, JobStatus, JobType, SavedJob
from app.models.notification import Notification
from app.models.user import Role, SeekerProfile, User

__all__ = [
    "Application", "ApplicationStatus", "Interview", "InterviewMode", "Company",
    "CompanyStatus", "Job", "JobStatus", "JobType", "SavedJob", "Notification",
    "Role", "SeekerProfile", "User",
]

"""The shape of the data the API accepts and returns."""
from datetime import date, datetime
from typing import Annotated

from pydantic import BaseModel, ConfigDict, EmailStr, Field, StringConstraints, field_validator

from app.models import ApplicationStatus, CompanyStatus, InterviewMode, JobStatus, JobType


def text(minimum: int, maximum: int):
    return Annotated[str, StringConstraints(strip_whitespace=True, min_length=minimum, max_length=maximum)]


class Message(BaseModel):
    message: str
    redirect: str | None = None


class ErrorOut(BaseModel):
    detail: str = Field(examples=["You have already applied for this job."])


# Accounts
class RegisterIn(BaseModel):
    name: text(2, 100) = Field(examples=["Rahim Uddin"])
    email: EmailStr = Field(examples=["rahim@example.com"])
    password: str = Field(min_length=8, max_length=128)


class LoginIn(BaseModel):
    email: str = Field(max_length=254, examples=["rahim@example.com"])
    password: str = Field(max_length=128)


class CsrfOut(BaseModel):
    csrf_token: str


class ProfileIn(BaseModel):
    headline: str = Field("", max_length=150, examples=["Junior Python developer"])
    skills: str = Field("", max_length=1000, examples=["Python, SQL, HTML"])
    experience: str = Field("", max_length=5000)
    location: str = Field("", max_length=100, examples=["Dhaka"])


class ProfileOut(ProfileIn):
    model_config = ConfigDict(from_attributes=True)
    has_resume: bool = False


# Hiring profile (company)
class CompanyIn(BaseModel):
    name: text(2, 150) = Field(examples=["Padma Software"])
    website: str = Field("", max_length=255, examples=["https://example.com"])
    location: text(2, 100) = Field(examples=["Dhaka"])
    description: str = Field("", max_length=5000)

    @field_validator("website")
    @classmethod
    def web_address_only(cls, value: str) -> str:
        value = value.strip()
        if value and not value.lower().startswith(("http://", "https://")):
            raise ValueError("The website must start with http:// or https://")
        return value


class CompanyOut(CompanyIn):
    model_config = ConfigDict(from_attributes=True)
    id: int
    status: CompanyStatus


# Jobs
class JobIn(BaseModel):
    title: text(3, 150) = Field(examples=["Python Developer"])
    description: text(20, 10000) = Field(examples=["Build and test web services for our customers."])
    skills: str = Field("", max_length=1000, examples=["Python, SQL"])
    location: text(2, 100) = Field(examples=["Dhaka"])
    type: JobType = Field(examples=["full_time"])
    salary: int = Field(ge=0, le=100_000_000, description="Monthly salary in BDT", examples=[45000])
    deadline: date = Field(examples=["2027-01-31"])


class JobOut(JobIn):
    id: int
    company_id: int
    company_name: str
    status: JobStatus
    is_hidden: bool
    created_at: datetime

    @classmethod
    def of(cls, job) -> "JobOut":
        data = {name: getattr(job, name) for name in cls.model_fields if name != "company_name"}
        # Stored rows are already checked, so skip the input rules when reading them back.
        return cls.model_construct(**data, company_name=job.company.name)


class JobListOut(BaseModel):
    jobs: list[JobOut]
    total: int
    page: int
    pages: int


class JobStatusIn(BaseModel):
    status: JobStatus = Field(examples=["open"])


# Applications
class ApplyIn(BaseModel):
    cover_letter: str = Field("", max_length=5000, examples=["I have built two projects with Python."])


class ApplicationStatusIn(BaseModel):
    status: ApplicationStatus = Field(examples=["shortlisted"])


class InterviewIn(BaseModel):
    scheduled_at: datetime = Field(examples=["2027-01-15T10:30"])
    mode: InterviewMode = Field(examples=["online"])
    place_or_link: text(3, 255) = Field(examples=["https://meet.example.com/abc"])
    note: str = Field("", max_length=2000)

    @field_validator("scheduled_at")
    @classmethod
    def local_time(cls, value: datetime) -> datetime:
        """Times are kept in the server's local time."""
        return value.astimezone().replace(tzinfo=None) if value.tzinfo else value


class InterviewOut(InterviewIn):
    model_config = ConfigDict(from_attributes=True)
    id: int


class ApplicationOut(BaseModel):
    id: int
    job_id: int
    job_title: str
    company_name: str
    status: ApplicationStatus
    cover_letter: str
    applied_at: datetime
    interviews: list[InterviewOut]

    @classmethod
    def fields_of(cls, application) -> dict:
        return dict(
            id=application.id, job_id=application.job_id, job_title=application.job.title,
            company_name=application.job.company.name, status=application.status,
            cover_letter=application.cover_letter, applied_at=application.applied_at,
            interviews=[
                InterviewOut.model_construct(**{n: getattr(i, n) for n in InterviewOut.model_fields})
                for i in application.interviews
            ],
        )

    @classmethod
    def of(cls, application) -> "ApplicationOut":
        return cls(**cls.fields_of(application))


class ApplicantOut(ApplicationOut):
    applicant_name: str
    applicant_email: str
    headline: str
    skills: str

    @classmethod
    def of(cls, application) -> "ApplicantOut":
        seeker, profile = application.seeker, application.seeker.profile
        return cls(
            **cls.fields_of(application), applicant_name=seeker.name, applicant_email=seeker.email,
            headline=profile.headline if profile else "", skills=profile.skills if profile else "",
        )


# Notifications and administration
class NotificationOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    message: str
    is_read: bool
    created_at: datetime


class CompanyDecisionIn(BaseModel):
    status: CompanyStatus = Field(examples=["rejected"])


class UserActiveIn(BaseModel):
    is_active: bool = Field(examples=[False])


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    name: str
    email: str
    role: str
    is_active: bool


class ReportOut(BaseModel):
    users: int
    jobs: int
    applications: int
    hires: int

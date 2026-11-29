from datetime import date, datetime
from enum import StrEnum

from sqlalchemy import ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base
from app.models.common import utc_now


class JobStatus(StrEnum):
    DRAFT = "draft"
    OPEN = "open"
    CLOSED = "closed"


class JobType(StrEnum):
    FULL_TIME = "full_time"
    PART_TIME = "part_time"
    CONTRACT = "contract"
    INTERNSHIP = "internship"

    @property
    def label(self) -> str:
        return self.value.replace("_", "-").capitalize()


class Job(Base):
    __tablename__ = "jobs"

    id: Mapped[int] = mapped_column(primary_key=True)
    company_id: Mapped[int] = mapped_column(ForeignKey("companies.id"), index=True)
    title: Mapped[str] = mapped_column(String(150))
    description: Mapped[str] = mapped_column(Text)
    skills: Mapped[str] = mapped_column(Text, default="")
    location: Mapped[str] = mapped_column(String(100))
    type: Mapped[str] = mapped_column(String(20))
    salary: Mapped[int] = mapped_column(default=0)
    deadline: Mapped[date]
    status: Mapped[str] = mapped_column(String(10), default=JobStatus.DRAFT, index=True)
    is_hidden: Mapped[bool] = mapped_column(default=False)
    created_at: Mapped[datetime] = mapped_column(default=utc_now)

    company = relationship("Company", back_populates="jobs")
    applications = relationship("Application", back_populates="job")

    def accepts_applications(self, today: date | None = None) -> bool:
        """True only if the job is visible to the public and still open."""
        return (
            self.status == JobStatus.OPEN
            and not self.is_hidden
            and self.company.is_visible
            and self.deadline >= (today or date.today())
        )


class SavedJob(Base):
    __tablename__ = "saved_jobs"

    seeker_id: Mapped[int] = mapped_column(ForeignKey("users.id"), primary_key=True)
    job_id: Mapped[int] = mapped_column(ForeignKey("jobs.id"), primary_key=True)
    saved_at: Mapped[datetime] = mapped_column(default=utc_now)

    job = relationship("Job")

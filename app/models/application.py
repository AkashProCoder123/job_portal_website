from datetime import datetime
from enum import StrEnum

from sqlalchemy import ForeignKey, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base
from app.models.common import utc_now


class ApplicationStatus(StrEnum):
    APPLIED = "applied"
    SHORTLISTED = "shortlisted"
    INTERVIEW = "interview"
    HIRED = "hired"
    REJECTED = "rejected"
    WITHDRAWN = "withdrawn"


class InterviewMode(StrEnum):
    ONLINE = "online"
    IN_PERSON = "in_person"
    PHONE = "phone"

    @property
    def label(self) -> str:
        return self.value.replace("_", " ").capitalize()


class Application(Base):
    __tablename__ = "applications"
    __table_args__ = (UniqueConstraint("job_id", "seeker_id", name="one_application_per_job"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    job_id: Mapped[int] = mapped_column(ForeignKey("jobs.id"), index=True)
    seeker_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    cover_letter: Mapped[str] = mapped_column(Text, default="")
    resume_path: Mapped[str] = mapped_column(String(255))
    status: Mapped[str] = mapped_column(String(15), default=ApplicationStatus.APPLIED)
    applied_at: Mapped[datetime] = mapped_column(default=utc_now)

    job = relationship("Job", back_populates="applications")
    seeker = relationship("User")
    interviews = relationship("Interview", back_populates="application", order_by="Interview.scheduled_at")


class Interview(Base):
    __tablename__ = "interviews"

    id: Mapped[int] = mapped_column(primary_key=True)
    application_id: Mapped[int] = mapped_column(ForeignKey("applications.id"), index=True)
    scheduled_at: Mapped[datetime]
    mode: Mapped[str] = mapped_column(String(15))
    place_or_link: Mapped[str] = mapped_column(String(255))
    note: Mapped[str] = mapped_column(Text, default="")

    application = relationship("Application", back_populates="interviews")

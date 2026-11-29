from enum import StrEnum

from sqlalchemy import String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class CompanyStatus(StrEnum):
    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"


class Company(Base):
    __tablename__ = "companies"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(150))
    website: Mapped[str] = mapped_column(String(255), default="")
    location: Mapped[str] = mapped_column(String(100), default="")
    description: Mapped[str] = mapped_column(Text, default="")
    status: Mapped[str] = mapped_column(String(10), default=CompanyStatus.PENDING)

    members = relationship("User", back_populates="company")

    @property
    def is_visible(self) -> bool:
        """Approved, and its owner has not been blocked."""
        return self.status == CompanyStatus.APPROVED and any(m.is_active for m in self.members)
    jobs = relationship("Job", back_populates="company")

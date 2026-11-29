from sqlalchemy import func, select

from app.models import SeekerProfile, User
from app.repositories.base import Repository


class UserRepository(Repository):
    def get(self, user_id: int) -> User | None:
        return self.session.get(User, user_id)

    def get_by_email(self, email: str) -> User | None:
        return self.session.scalar(select(User).where(User.email == email.lower()))

    def list_all(self) -> list[User]:
        return list(self.session.scalars(select(User).order_by(User.id)))

    def get_profile(self, user_id: int) -> SeekerProfile | None:
        return self.session.get(SeekerProfile, user_id)

    def count(self) -> int:
        return self.session.scalar(select(func.count()).select_from(User))

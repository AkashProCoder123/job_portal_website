from sqlalchemy import func, select, update

from app.models import Notification
from app.repositories.base import Repository


class NotificationRepository(Repository):
    def for_user(self, user_id: int) -> list[Notification]:
        query = (
            select(Notification)
            .where(Notification.user_id == user_id)
            .order_by(Notification.id.desc())
        )
        return list(self.session.scalars(query))

    def unread_count(self, user_id: int) -> int:
        query = (
            select(func.count())
            .select_from(Notification)
            .where(Notification.user_id == user_id, Notification.is_read.is_(False))
        )
        return self.session.scalar(query)

    def mark_all_read(self, user_id: int) -> None:
        self.session.execute(
            update(Notification).where(Notification.user_id == user_id).values(is_read=True)
        )
        self.session.commit()

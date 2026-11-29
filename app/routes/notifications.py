from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.dependencies import current_user, get_db
from app.models import User
from app.repositories import NotificationRepository
from app.schemas import Message, NotificationOut

router = APIRouter(prefix="/notifications", tags=["Notifications"])


@router.get("", response_model=list[NotificationOut], summary="Read my notifications")
def read_notifications(user: User = Depends(current_user), db: Session = Depends(get_db)):
    return NotificationRepository(db).for_user(user.id)


@router.post("/read", response_model=Message, summary="Mark all my notifications as read")
def mark_read(user: User = Depends(current_user), db: Session = Depends(get_db)):
    NotificationRepository(db).mark_all_read(user.id)
    return Message(message="All notifications are marked as read.")

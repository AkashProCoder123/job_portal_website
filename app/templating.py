"""Jinja2 setup shared by all pages."""
from fastapi import Request
from fastapi.templating import Jinja2Templates

from app.config import BASE_DIR
from app.models import JobType, InterviewMode
from app.repositories import NotificationRepository
from app.security import csrf_token

templates = Jinja2Templates(directory=BASE_DIR / "app" / "templates")
templates.env.filters["taka"] = lambda amount: f"৳{amount:,}" if amount else "Negotiable"
templates.env.filters["day"] = lambda value: value.strftime("%d %b %Y")
templates.env.filters["moment"] = lambda value: value.strftime("%d %b %Y, %I:%M %p")
templates.env.filters["job_type"] = lambda value: JobType(value).label
templates.env.filters["mode"] = lambda value: InterviewMode(value).label


def render(request: Request, name: str, user=None, status_code: int = 200, **context):
    unread = 0
    if user is not None:
        with request.app.state.session_factory() as db:
            unread = NotificationRepository(db).unread_count(user.id)
    context.update(user=user, unread=unread, csrf=csrf_token(request))
    return templates.TemplateResponse(request, name, context, status_code=status_code)

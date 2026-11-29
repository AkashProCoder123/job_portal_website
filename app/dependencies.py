"""Builds the objects each request needs (database session, services, current user)."""
from fastapi import Depends, Request
from sqlalchemy.orm import Session

from app.errors import NotLoggedIn, PermissionDenied
from app.models import Role, User
from app.repositories import (ApplicationRepository, CompanyRepository, JobRepository,
                              NotificationRepository, UserRepository)
from app.services.admin_service import AdminService
from app.services.application_service import ApplicationService
from app.services.auth_service import AuthService
from app.services.company_service import CompanyService
from app.services.job_service import JobService
from app.services.notifications import EmailCreator, InAppCreator
from app.services.observers import ActivityLogger, SeekerNotifier
from app.services.profile_service import ProfileService
from app.services.search_service import JobSearchService


def get_db(request: Request):
    with request.app.state.session_factory() as session:
        yield session


def optional_user(request: Request, db: Session = Depends(get_db)) -> User | None:
    user_id = request.session.get("user_id")
    if user_id is None:
        return None
    user = UserRepository(db).get(user_id)
    if user is None or not user.is_active:  # blocked or deleted since logging in
        request.session.clear()
        return None
    return user


def current_user(user: User | None = Depends(optional_user)) -> User:
    if user is None:
        raise NotLoggedIn()
    return user


def member(user: User = Depends(current_user)) -> User:
    if user.role != Role.MEMBER:
        raise PermissionDenied("Administrator accounts cannot apply for or post jobs.")
    return user


def admin(user: User = Depends(current_user)) -> User:
    if user.role != Role.ADMIN:
        raise PermissionDenied("Only the administrator can do this.")
    return user


def auth_service(request: Request, db: Session = Depends(get_db)) -> AuthService:
    return AuthService(UserRepository(db), request.app.state.login_limiter)


def profile_service(request: Request, db: Session = Depends(get_db)) -> ProfileService:
    return ProfileService(UserRepository(db), request.app.state.resume_storage)


def company_service(request: Request, db: Session = Depends(get_db)) -> CompanyService:
    return CompanyService(CompanyRepository(db), request.app.state.settings.require_company_approval)


def job_service(db: Session = Depends(get_db)) -> JobService:
    return JobService(JobRepository(db))


def search_service(db: Session = Depends(get_db)) -> JobSearchService:
    return JobSearchService(JobRepository(db))


def notification_creators(request: Request, db: Session = Depends(get_db)) -> list:
    return [
        InAppCreator(NotificationRepository(db)),
        EmailCreator(request.app.state.email_gateway),
    ]


def application_service(request: Request, db: Session = Depends(get_db),
                        creators: list = Depends(notification_creators)) -> ApplicationService:
    return ApplicationService(
        ApplicationRepository(db),
        observers=[SeekerNotifier(creators), ActivityLogger()],
        jobs=JobRepository(db),
        users=UserRepository(db),
        storage=request.app.state.resume_storage,
    )


def admin_service(db: Session = Depends(get_db),
                  creators: list = Depends(notification_creators)) -> AdminService:
    return AdminService(UserRepository(db), CompanyRepository(db), JobRepository(db),
                        ApplicationRepository(db), creators)

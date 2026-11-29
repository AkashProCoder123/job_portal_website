"""The web pages. They only read data; every change goes through the API."""
from urllib.parse import quote, urlencode

from fastapi import APIRouter, Depends, Request
from fastapi.responses import RedirectResponse
from sqlalchemy.orm import Session

from app.dependencies import (admin_service, get_db, job_service, optional_user,
                              profile_service, search_service)
from app.errors import NotFound, PermissionDenied
from app.models import ApplicationStatus, InterviewMode, JobType, Role, User
from app.repositories import (ApplicationRepository, CompanyRepository, JobRepository,
                              NotificationRepository, UserRepository)
from app.routes.jobs import choose_ranking
from app.services.admin_service import AdminService
from app.services.application_service import allowed_moves_for
from app.services.job_service import JobService
from app.services.profile_service import ProfileService
from app.services.search_service import JobSearchService, SearchFilters
from app.templating import render

router = APIRouter(include_in_schema=False)


class LoginNeeded(Exception):
    def __init__(self, path: str):
        self.path = path


def login_redirect(request: Request, error: LoginNeeded) -> RedirectResponse:
    return RedirectResponse(f"/login?next={quote(error.path)}", status_code=303)


def page_member(request: Request, user: User | None = Depends(optional_user)) -> User:
    if user is None:
        raise LoginNeeded(request.url.path)
    if user.role != Role.MEMBER:
        raise PermissionDenied("This page is for member accounts. The admin uses the admin panel.")
    return user


def _number(value: str) -> int | None:
    """Empty or invalid search boxes are ignored."""
    return min(int(value), 100_000_000) if value.isdecimal() else None


@router.get("/")
def home(request: Request, keyword: str = "", location: str = "", type: str = "",
         min_salary: str = "", sort: str = "newest", page: str = "1",
         user: User | None = Depends(optional_user),
         search: JobSearchService = Depends(search_service),
         profiles: ProfileService = Depends(profile_service)):
    job_type = type if type in list(JobType) else ""
    filters = SearchFilters(keyword[:100], location[:100], job_type, _number(min_salary))
    result = search.search(filters, choose_ranking(sort, user, profiles), _number(page) or 1)
    query = {"keyword": keyword, "location": location, "type": job_type,
             "min_salary": min_salary, "sort": sort}
    base = urlencode({key: value for key, value in query.items() if value})
    return render(request, "home.html", user, result=result, query=query, base_query=base,
                  job_types=list(JobType))


@router.get("/register")
def register_page(request: Request, user: User | None = Depends(optional_user)):
    return RedirectResponse("/", 303) if user else render(request, "register.html", user)


@router.get("/login")
def login_page(request: Request, next: str = "", user: User | None = Depends(optional_user)):
    if user:
        return RedirectResponse("/", 303)
    # Only paths on this site, so the login page cannot send people elsewhere.
    safe = next if next.startswith("/") and not next.startswith(("//", "/\\")) else ""
    return render(request, "login.html", user, next=safe)


@router.get("/jobs/new")
def new_job(request: Request, user: User = Depends(page_member)):
    if user.company is None:
        return RedirectResponse("/company?next=/jobs/new", 303)
    return render(request, "job_form.html", user, job=None, job_types=list(JobType))


@router.get("/jobs/{job_id}")
def job_detail(job_id: int, request: Request, user: User | None = Depends(optional_user),
               service: JobService = Depends(job_service), db: Session = Depends(get_db),
               profiles: ProfileService = Depends(profile_service)):
    job = service.get_visible(job_id, user)
    application = saved = profile = None
    is_owner = False
    if user and user.role == Role.MEMBER:
        is_owner = user.company_id == job.company_id
        application = ApplicationRepository(db).find(job.id, user.id)
        saved = service.jobs.get_saved(user.id, job.id)
        profile = profiles.get(user)
    return render(request, "job_detail.html", user, job=job, application=application,
                  saved=saved, profile=profile, is_owner=is_owner,
                  is_open=job.accepts_applications())


@router.get("/jobs/{job_id}/edit")
def edit_job(job_id: int, request: Request, user: User = Depends(page_member),
             service: JobService = Depends(job_service)):
    job = service.get_owned(job_id, user)
    return render(request, "job_form.html", user, job=job, job_types=list(JobType))


@router.get("/jobs/{job_id}/applicants")
def applicants(job_id: int, request: Request, user: User = Depends(page_member),
               service: JobService = Depends(job_service), db: Session = Depends(get_db)):
    job = service.get_owned(job_id, user)
    rows = [(a, allowed_moves_for(user, a)) for a in ApplicationRepository(db).for_job(job.id)]
    return render(request, "applicants.html", user, job=job, rows=rows,
                  modes=list(InterviewMode), statuses=ApplicationStatus)


@router.get("/dashboard")
def dashboard(request: Request, user: User = Depends(page_member), db: Session = Depends(get_db)):
    jobs = JobRepository(db).for_company(user.company_id) if user.company_id else []
    return render(request, "dashboard.html", user, jobs=jobs)


@router.get("/company")
def company_page(request: Request, next: str = "", user: User = Depends(page_member)):
    return render(request, "company.html", user, company=user.company,
                  next="/jobs/new" if next == "/jobs/new" else "")


@router.get("/profile")
def profile_page(request: Request, user: User = Depends(page_member),
                 profiles: ProfileService = Depends(profile_service)):
    return render(request, "profile.html", user, profile=profiles.get(user))


@router.get("/my-applications")
def my_applications(request: Request, user: User = Depends(page_member),
                    db: Session = Depends(get_db)):
    rows = [(a, allowed_moves_for(user, a)) for a in ApplicationRepository(db).for_seeker(user.id)]
    saved = JobRepository(db).saved_by(user.id)
    return render(request, "my_applications.html", user, rows=rows, saved=saved)


@router.get("/notifications")
def notifications_page(request: Request, user: User | None = Depends(optional_user),
                       db: Session = Depends(get_db)):
    if user is None:
        raise LoginNeeded("/notifications")
    items = NotificationRepository(db).for_user(user.id)
    return render(request, "notifications.html", user, items=items)


@router.get("/admin")
def admin_page(request: Request, user: User | None = Depends(optional_user),
               db: Session = Depends(get_db), service: AdminService = Depends(admin_service)):
    if user is None:
        raise LoginNeeded("/admin")
    if user.role != Role.ADMIN:
        raise PermissionDenied("Only the administrator can open this page.")
    return render(request, "admin.html", user, report=service.report(),
                  companies=CompanyRepository(db).list_all(),
                  users=UserRepository(db).list_all(), jobs=JobRepository(db).list_all())

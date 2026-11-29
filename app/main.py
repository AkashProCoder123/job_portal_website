"""Creates the web application. Run with:  uvicorn app.main:app --reload"""
import logging

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from starlette.exceptions import HTTPException
from starlette.middleware.sessions import SessionMiddleware

from app.config import BASE_DIR, Settings, get_settings
from app.database import make_session_factory
from app.errors import AppError
from app.routes import api_router, pages
from app.security import PAGE_POLICY, SECURITY_HEADERS
from app.services.auth_service import LoginLimiter
from app.services.email import ConsoleEmailAdapter, SmtpEmailAdapter
from app.services.files import ResumeStorage
from app.templating import render

DESCRIPTION = """
API of the Job Portal, where anyone can post jobs and job seekers can apply.

**To try requests that change data:** call `GET /api/auth/csrf`, copy the token, press
**Authorize** and paste it. Then call `POST /api/auth/login`. Logging in creates a new
token, so call `GET /api/auth/csrf` again and authorize with the new one.
"""


def make_email_gateway(settings: Settings):
    if settings.smtp_host:
        return SmtpEmailAdapter(settings.smtp_host, settings.smtp_port, settings.smtp_sender,
                                settings.smtp_user, settings.smtp_password)
    return ConsoleEmailAdapter()


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or get_settings()
    app = FastAPI(title="Job Portal", version="1.0.0", description=DESCRIPTION)
    app.state.settings = settings
    app.state.session_factory = make_session_factory(settings.database_url)
    app.state.resume_storage = ResumeStorage(settings.resume_dir)
    app.state.email_gateway = make_email_gateway(settings)
    app.state.login_limiter = LoginLimiter()

    app.add_middleware(
        SessionMiddleware, secret_key=settings.secret_key, session_cookie="jobportal_session",
        max_age=settings.session_hours * 3600, same_site="lax", https_only=settings.cookie_secure,
    )

    @app.middleware("http")
    async def security_headers(request: Request, call_next):
        response = await call_next(request)
        response.headers.update(SECURITY_HEADERS)
        # The Swagger page loads its files from a CDN, so the strict policy skips it.
        if request.url.path not in ("/docs", "/redoc"):
            response.headers["Content-Security-Policy"] = PAGE_POLICY
        if not request.url.path.startswith("/static"):
            response.headers["Cache-Control"] = "no-store"
        return response

    def error_response(request: Request, status: int, message: str):
        if request.url.path.startswith("/api"):
            return JSONResponse({"detail": message}, status_code=status)
        return render(request, "error.html", None, status_code=status, code=status, message=message)

    @app.exception_handler(AppError)
    def handle_app_error(request: Request, error: AppError):
        return error_response(request, error.status_code, error.message)

    @app.exception_handler(HTTPException)
    def handle_http_error(request: Request, error: HTTPException):
        return error_response(request, error.status_code, str(error.detail))

    app.add_exception_handler(pages.LoginNeeded, pages.login_redirect)
    app.mount("/static", StaticFiles(directory=BASE_DIR / "app" / "static"), name="static")
    app.include_router(api_router)
    app.include_router(pages.router)
    return app


logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")


def __getattr__(name: str):
    """Build `app` only when the server asks for it, so importing this file has no side effects."""
    if name == "app":
        globals()["app"] = create_app()
        return globals()["app"]
    raise AttributeError(name)

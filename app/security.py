"""Sessions, CSRF protection and browser security headers."""
import secrets

from fastapi import Request, Security
from fastapi.security import APIKeyHeader

from app.errors import PermissionDenied

SAFE_METHODS = {"GET", "HEAD", "OPTIONS"}
csrf_header = APIKeyHeader(
    name="X-CSRF-Token", auto_error=False,
    description="Needed for every request that changes data. Get it from GET /api/auth/csrf.",
)


def csrf_token(request: Request) -> str:
    if "csrf" not in request.session:
        request.session["csrf"] = secrets.token_urlsafe(32)
    return request.session["csrf"]


def check_csrf(request: Request, token: str | None = Security(csrf_header)) -> None:
    if request.method in SAFE_METHODS:
        return
    expected = request.session.get("csrf")
    if not expected or not token or not secrets.compare_digest(token.encode(), expected.encode()):
        raise PermissionDenied("The security token is missing or old. Reload the page and try again.")


def log_in(request: Request, user_id: int) -> None:
    """Start a fresh session, so an old cookie or token cannot be reused."""
    request.session.clear()
    request.session["user_id"] = user_id
    csrf_token(request)


SECURITY_HEADERS = {
    "X-Content-Type-Options": "nosniff",
    "X-Frame-Options": "DENY",
    "Referrer-Policy": "same-origin",
}
PAGE_POLICY = "default-src 'self'; form-action 'self'; frame-ancestors 'none'; base-uri 'self'"

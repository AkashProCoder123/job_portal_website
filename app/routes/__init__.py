"""One file per module."""
from fastapi import APIRouter, Depends

from app.routes import admin, applications, auth, companies, jobs, notifications, profile
from app.schemas import ErrorOut
from app.security import check_csrf

api_router = APIRouter(
    prefix="/api",
    dependencies=[Depends(check_csrf)],
    responses={
        401: {"model": ErrorOut, "description": "Not logged in"},
        403: {"model": ErrorOut, "description": "Not allowed, or the CSRF token is wrong"},
    },
)
for module in (auth, profile, companies, jobs, applications, notifications, admin):
    api_router.include_router(module.router)

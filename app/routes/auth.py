from fastapi import APIRouter, Depends, Request

from app.dependencies import auth_service
from app.models import Role
from app.schemas import CsrfOut, ErrorOut, LoginIn, Message, RegisterIn
from app.security import csrf_token, log_in
from app.services.auth_service import AuthService

router = APIRouter(prefix="/auth", tags=["Accounts"])


@router.get("/csrf", response_model=CsrfOut, summary="Get the security token for this session")
def get_csrf(request: Request):
    return CsrfOut(csrf_token=csrf_token(request))


@router.post("/register", response_model=Message, status_code=201, summary="Create an account",
             responses={409: {"model": ErrorOut, "description": "Email already used"}})
def register(data: RegisterIn, request: Request, service: AuthService = Depends(auth_service)):
    user = service.register(data.name, data.email, data.password)
    log_in(request, user.id)
    return Message(message="Your account is ready.", redirect="/profile")


@router.post("/login", response_model=Message, summary="Log in",
             responses={429: {"model": ErrorOut, "description": "Too many failed attempts"}})
def login(data: LoginIn, request: Request, service: AuthService = Depends(auth_service)):
    user = service.authenticate(data.email, data.password)
    log_in(request, user.id)
    return Message(message="Welcome back.", redirect="/admin" if user.role == Role.ADMIN else "/")


@router.post("/logout", response_model=Message, summary="Log out")
def logout(request: Request):
    request.session.clear()
    return Message(message="You are logged out.", redirect="/")

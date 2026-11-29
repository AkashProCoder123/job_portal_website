from fastapi import APIRouter, Depends

from app.dependencies import company_service, member
from app.errors import NotFound
from app.models import User
from app.schemas import CompanyIn, CompanyOut, ErrorOut
from app.services.company_service import CompanyService

router = APIRouter(prefix="/companies", tags=["Hiring profile"])


@router.get("/mine", response_model=CompanyOut, summary="Read my hiring profile")
def my_company(user: User = Depends(member)):
    if user.company is None:
        raise NotFound("You have not added a hiring profile yet.")
    return user.company


@router.post("", response_model=CompanyOut, status_code=201,
             summary="Add the company or person who is hiring",
             responses={409: {"model": ErrorOut, "description": "Already added"}})
def register_company(data: CompanyIn, user: User = Depends(member),
                     service: CompanyService = Depends(company_service)):
    return service.register(user, **data.model_dump())


@router.put("/{company_id}", response_model=CompanyOut, summary="Edit my hiring profile")
def update_company(company_id: int, data: CompanyIn, user: User = Depends(member),
                   service: CompanyService = Depends(company_service)):
    return service.update(company_id, user, **data.model_dump())

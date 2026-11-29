from fastapi import APIRouter, Depends

from app.dependencies import admin, admin_service
from app.schemas import (CompanyDecisionIn, CompanyOut, Message, ReportOut, UserActiveIn, UserOut)
from app.services.admin_service import AdminService

router = APIRouter(prefix="/admin", tags=["Administration"], dependencies=[Depends(admin)])


@router.patch("/companies/{company_id}", response_model=CompanyOut,
              summary="Approve or reject a hiring profile")
def decide_company(company_id: int, data: CompanyDecisionIn,
                   service: AdminService = Depends(admin_service)):
    return service.set_company_status(company_id, data.status)


@router.patch("/users/{user_id}", response_model=UserOut, summary="Block or unblock a user")
def set_user_active(user_id: int, data: UserActiveIn,
                    service: AdminService = Depends(admin_service)):
    return service.set_user_active(user_id, data.is_active)


@router.delete("/jobs/{job_id}", response_model=Message, summary="Remove a bad job post")
def hide_job(job_id: int, service: AdminService = Depends(admin_service)):
    service.hide_job(job_id)
    return Message(message="The job post was removed.")


@router.get("/reports", response_model=ReportOut, summary="Totals for the whole site")
def reports(service: AdminService = Depends(admin_service)):
    return service.report()

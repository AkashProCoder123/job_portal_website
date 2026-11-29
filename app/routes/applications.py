from fastapi import APIRouter, Depends
from fastapi.responses import FileResponse

from app.dependencies import application_service, job_service, member
from app.models import User
from app.schemas import (ApplicantOut, ApplicationOut, ApplicationStatusIn, ApplyIn, ErrorOut,
                         InterviewIn, InterviewOut)
from app.services.application_service import ApplicationService
from app.services.job_service import JobService

router = APIRouter(tags=["Applications"])
CONFLICT = {409: {"model": ErrorOut, "description": "Already applied, or move not allowed"}}


@router.post("/jobs/{job_id}/applications", response_model=ApplicationOut, status_code=201,
             summary="Apply for a job", responses=CONFLICT)
def apply(job_id: int, data: ApplyIn, user: User = Depends(member),
          service: ApplicationService = Depends(application_service)):
    return ApplicationOut.of(service.apply(job_id, user.id, data.cover_letter))


@router.get("/applications/me", response_model=list[ApplicationOut], summary="Track my applications")
def my_applications(user: User = Depends(member),
                    service: ApplicationService = Depends(application_service)):
    return [ApplicationOut.of(a) for a in service.repo.for_seeker(user.id)]


@router.get("/jobs/{job_id}/applications", response_model=list[ApplicantOut],
            summary="List the applicants for my job")
def applicants(job_id: int, user: User = Depends(member),
               jobs: JobService = Depends(job_service),
               service: ApplicationService = Depends(application_service)):
    jobs.get_owned(job_id, user)
    return [ApplicantOut.of(a) for a in service.repo.for_job(job_id)]


@router.get("/applications/{application_id}/resume", response_class=FileResponse,
            summary="Download the resume sent with an application")
def application_resume(application_id: int, user: User = Depends(member),
                       service: ApplicationService = Depends(application_service)):
    application = service.get_for(application_id, user)
    return FileResponse(service.storage.path(application.resume_path), media_type="application/pdf",
                        filename=f"resume-{application.id}.pdf")


@router.patch("/applications/{application_id}/status", response_model=ApplicationOut,
              summary="Change the stage, or withdraw", responses=CONFLICT)
def change_status(application_id: int, data: ApplicationStatusIn, user: User = Depends(member),
                  service: ApplicationService = Depends(application_service)):
    return ApplicationOut.of(service.change_status(application_id, data.status, user))


@router.post("/applications/{application_id}/interviews", response_model=InterviewOut,
             status_code=201, summary="Schedule an interview", responses=CONFLICT)
def schedule_interview(application_id: int, data: InterviewIn, user: User = Depends(member),
                       service: ApplicationService = Depends(application_service)):
    return service.schedule_interview(application_id, user, **data.model_dump())

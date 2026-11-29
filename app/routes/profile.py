from fastapi import APIRouter, Depends, File, UploadFile
from fastapi.responses import FileResponse

from app.dependencies import member, profile_service
from app.errors import NotFound
from app.models import User
from app.schemas import ErrorOut, ProfileIn, ProfileOut
from app.services.files import MAX_RESUME_BYTES
from app.services.profile_service import ProfileService

router = APIRouter(prefix="/profile", tags=["Profile"])


def to_out(profile) -> ProfileOut:
    return ProfileOut(
        headline=profile.headline, skills=profile.skills, experience=profile.experience,
        location=profile.location, has_resume=bool(profile.resume_path),
    )


@router.get("", response_model=ProfileOut, summary="Read my profile")
def read_profile(user: User = Depends(member), service: ProfileService = Depends(profile_service)):
    return to_out(service.get(user))


@router.put("", response_model=ProfileOut, summary="Update my profile")
def update_profile(data: ProfileIn, user: User = Depends(member),
                   service: ProfileService = Depends(profile_service)):
    return to_out(service.update(user, **data.model_dump()))


@router.post("/resume", response_model=ProfileOut, summary="Upload my resume (PDF, up to 2 MB)",
             responses={422: {"model": ErrorOut, "description": "Not a PDF, or too large"}})
def upload_resume(resume: UploadFile = File(...), user: User = Depends(member),
                  service: ProfileService = Depends(profile_service)):
    content = resume.file.read(MAX_RESUME_BYTES + 1)  # never read more than needed
    return to_out(service.upload_resume(user, resume.filename or "", content))


@router.get("/resume", response_class=FileResponse, summary="Download my current resume")
def download_resume(user: User = Depends(member),
                    service: ProfileService = Depends(profile_service)):
    profile = service.get(user)
    if not profile.resume_path:
        raise NotFound("You have not uploaded a resume.")
    return FileResponse(service.storage.path(profile.resume_path), media_type="application/pdf",
                        filename="my-resume.pdf")

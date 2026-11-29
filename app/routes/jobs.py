from enum import StrEnum

from fastapi import APIRouter, Depends, Query

from app.dependencies import job_service, member, optional_user, profile_service, search_service
from app.models import JobType, Role, User
from app.schemas import ErrorOut, JobIn, JobListOut, JobOut, JobStatusIn, Message
from app.services.job_service import JobService
from app.services.profile_service import ProfileService
from app.services.ranking import BestSkillMatch, HighestSalary, NewestFirst, RankingStrategy
from app.services.search_service import JobSearchService, SearchFilters

router = APIRouter(tags=["Jobs"])


class SortOrder(StrEnum):
    NEWEST = "newest"
    SALARY = "salary"
    SKILLS = "skills"


def choose_ranking(sort: str, user: User | None, profiles: ProfileService) -> RankingStrategy:
    """Pick the strategy. Skill match needs a logged-in member, otherwise newest first."""
    if sort == SortOrder.SALARY:
        return HighestSalary()
    if sort == SortOrder.SKILLS and user is not None and user.role == Role.MEMBER:
        return BestSkillMatch(profiles.get(user).skills)
    return NewestFirst()


@router.get("/jobs", response_model=JobListOut, summary="Search open jobs")
def search_jobs(
    keyword: str = Query("", max_length=100, description="Title, description, skill or company"),
    location: str = Query("", max_length=100),
    type: JobType | None = None,
    min_salary: int | None = Query(None, ge=0, le=100_000_000),
    sort: SortOrder = SortOrder.NEWEST,
    page: int = Query(1, ge=1, le=100_000),
    user: User | None = Depends(optional_user),
    search: JobSearchService = Depends(search_service),
    profiles: ProfileService = Depends(profile_service),
):
    filters = SearchFilters(keyword, location, type or "", min_salary)
    result = search.search(filters, choose_ranking(sort, user, profiles), page)
    return JobListOut(jobs=[JobOut.of(job) for job in result.jobs], total=result.total,
                      page=result.page, pages=result.pages)


@router.get("/jobs/{job_id}", response_model=JobOut, summary="View one job",
            responses={404: {"model": ErrorOut}})
def view_job(job_id: int, user: User | None = Depends(optional_user),
             service: JobService = Depends(job_service)):
    return JobOut.of(service.get_visible(job_id, user))


@router.post("/jobs", response_model=JobOut, status_code=201, summary="Create a draft job")
def create_job(data: JobIn, user: User = Depends(member),
               service: JobService = Depends(job_service)):
    job = service.create(user, **data.model_dump())
    job.company = user.company
    return JobOut.of(job)


@router.put("/jobs/{job_id}", response_model=JobOut, summary="Edit my job")
def update_job(job_id: int, data: JobIn, user: User = Depends(member),
               service: JobService = Depends(job_service)):
    return JobOut.of(service.update(job_id, user, **data.model_dump()))


@router.patch("/jobs/{job_id}/status", response_model=JobOut, summary="Publish or close my job",
              responses={409: {"model": ErrorOut, "description": "Move not allowed"}})
def change_job_status(job_id: int, data: JobStatusIn, user: User = Depends(member),
                      service: JobService = Depends(job_service)):
    return JobOut.of(service.change_status(job_id, user, data.status))


@router.post("/jobs/{job_id}/save", response_model=Message, summary="Save a job")
def save_job(job_id: int, user: User = Depends(member),
             service: JobService = Depends(job_service)):
    service.save_for(job_id, user)
    return Message(message="Job saved.")


@router.delete("/jobs/{job_id}/save", response_model=Message, summary="Remove a saved job")
def unsave_job(job_id: int, user: User = Depends(member),
               service: JobService = Depends(job_service)):
    service.unsave_for(job_id, user)
    return Message(message="Job removed from your saved list.")


@router.get("/saved-jobs", response_model=list[JobOut], summary="List my saved jobs")
def saved_jobs(user: User = Depends(member), service: JobService = Depends(job_service)):
    return [JobOut.of(saved.job) for saved in service.jobs.saved_by(user.id)]

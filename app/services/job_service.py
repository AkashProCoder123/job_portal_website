"""Rules for posting jobs and saving them."""
from datetime import date

from app.errors import InvalidInput, InvalidStatusChange, NotFound, PermissionDenied
from app.models import CompanyStatus, Job, JobStatus, Role, SavedJob, User

ALLOWED_JOB_MOVES = {
    JobStatus.DRAFT: {JobStatus.OPEN},
    JobStatus.OPEN: {JobStatus.CLOSED},
    JobStatus.CLOSED: {JobStatus.OPEN},
}


class JobService:
    def __init__(self, jobs):
        self.jobs = jobs

    @staticmethod
    def _require_approved(owner: User) -> None:
        if owner.company is None:
            raise PermissionDenied("Add your company or hiring name before posting a job.")
        if owner.company.status != CompanyStatus.APPROVED:
            raise PermissionDenied("Your company must be approved before you can post jobs.")

    def create(self, owner: User, **fields) -> Job:
        self._require_approved(owner)
        self._check_deadline(fields["deadline"])
        job = Job(company_id=owner.company_id, status=JobStatus.DRAFT, **fields)
        return self.jobs.save(job)

    def get_owned(self, job_id: int, owner: User) -> Job:
        job = self.jobs.get(job_id)
        if job is None:
            raise NotFound("Job not found.")
        if owner.role != Role.MEMBER or job.company_id != owner.company_id:
            raise PermissionDenied()
        return job

    def update(self, job_id: int, owner: User, **fields) -> Job:
        job = self.get_owned(job_id, owner)
        self._require_approved(owner)
        self._check_deadline(fields["deadline"])
        for name, value in fields.items():
            setattr(job, name, value)
        return self.jobs.save(job)

    def change_status(self, job_id: int, owner: User, new_status: JobStatus) -> Job:
        job = self.get_owned(job_id, owner)
        if new_status not in ALLOWED_JOB_MOVES[JobStatus(job.status)]:
            raise InvalidStatusChange(f"A {job.status} job cannot become {new_status.value}.")
        if new_status == JobStatus.OPEN:
            self._require_approved(owner)
            self._check_deadline(job.deadline)
            if job.is_hidden:
                raise PermissionDenied("The administrator removed this job.")
        job.status = new_status
        return self.jobs.save(job)

    def get_visible(self, job_id: int, viewer: User | None) -> Job:
        """Everyone sees open jobs. The poster, admins and applicants can also see others."""
        job = self.jobs.get(job_id)
        if job is None:
            raise NotFound("Job not found.")
        if job.accepts_applications():
            return job
        if viewer is not None:
            if viewer.role == Role.ADMIN:
                return job
            if viewer.company_id == job.company_id:
                return job
            if any(a.seeker_id == viewer.id for a in job.applications):
                return job
        raise NotFound("Job not found.")

    def save_for(self, job_id: int, seeker: User) -> None:
        job = self.jobs.get(job_id)
        if job is None or not job.accepts_applications():
            raise NotFound("Job not found.")
        if self.jobs.get_saved(seeker.id, job_id) is None:
            self.jobs.save(SavedJob(seeker_id=seeker.id, job_id=job_id))

    def unsave_for(self, job_id: int, seeker: User) -> None:
        saved = self.jobs.get_saved(seeker.id, job_id)
        if saved:
            self.jobs.remove_saved(saved)

    @staticmethod
    def _check_deadline(deadline: date) -> None:
        if deadline < date.today():
            raise InvalidInput("The deadline cannot be in the past.")

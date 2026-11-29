"""STRATEGY pattern: each way of ordering search results is its own class."""
from abc import ABC, abstractmethod

from app.models import Job


def split_skills(text: str) -> set[str]:
    """'Python, SQL' -> {'python', 'sql'}"""
    return {part.strip().lower() for part in text.split(",") if part.strip()}


class RankingStrategy(ABC):
    @abstractmethod
    def rank(self, jobs: list[Job]) -> list[Job]:
        """Return the jobs in display order."""


class NewestFirst(RankingStrategy):
    def rank(self, jobs):
        return sorted(jobs, key=lambda job: (job.created_at, job.id), reverse=True)


class HighestSalary(RankingStrategy):
    def rank(self, jobs):
        return sorted(NewestFirst().rank(jobs), key=lambda job: job.salary, reverse=True)


class BestSkillMatch(RankingStrategy):
    def __init__(self, seeker_skills: str):
        self.seeker_skills = split_skills(seeker_skills)

    def score(self, job: Job) -> float:
        """Share of the job's required skills that the seeker has (0 to 1)."""
        required = split_skills(job.skills)
        if not required:
            return 0.0
        return len(required & self.seeker_skills) / len(required)

    def rank(self, jobs):
        return sorted(NewestFirst().rank(jobs), key=self.score, reverse=True)

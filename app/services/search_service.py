from dataclasses import dataclass
from math import ceil

from app.models import Job
from app.services.ranking import RankingStrategy


@dataclass
class SearchFilters:
    keyword: str = ""
    location: str = ""
    job_type: str = ""
    min_salary: int | None = None


@dataclass
class SearchPage:
    jobs: list[Job]
    total: int
    page: int
    pages: int


class JobSearchService:
    PAGE_SIZE = 10

    def __init__(self, jobs):
        self.jobs = jobs

    def search(self, filters: SearchFilters, ranking: RankingStrategy, page: int = 1) -> SearchPage:
        found = self.jobs.find_open(
            keyword=filters.keyword.strip(),
            location=filters.location.strip(),
            job_type=filters.job_type,
            min_salary=filters.min_salary,
        )
        ranked = ranking.rank(found)
        pages = max(1, ceil(len(ranked) / self.PAGE_SIZE))
        page = min(max(page, 1), pages)
        start = (page - 1) * self.PAGE_SIZE
        return SearchPage(ranked[start:start + self.PAGE_SIZE], len(ranked), page, pages)

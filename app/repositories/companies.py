from sqlalchemy import select

from app.models import Company, User
from app.repositories.base import Repository


class CompanyRepository(Repository):
    def get(self, company_id: int) -> Company | None:
        return self.session.get(Company, company_id)

    def list_all(self) -> list[Company]:
        return list(self.session.scalars(select(Company).order_by(Company.id.desc())))

    def create_for(self, company: Company, owner: User) -> Company:
        """Save a new company and link it to its owner in one transaction."""
        owner.company = company
        return self.save(company)

"""The "who is hiring" profile that a member fills in before posting jobs.

By default it is approved immediately, so anyone can post. Setting
REQUIRE_COMPANY_APPROVAL=true makes an administrator approve it first.
"""
from app.errors import Conflict, NotFound, PermissionDenied
from app.models import Company, CompanyStatus, User


class CompanyService:
    def __init__(self, companies, require_approval: bool = False):
        self.companies = companies
        self.require_approval = require_approval

    def register(self, owner: User, **fields) -> Company:
        if owner.company_id:
            raise Conflict("You have already added your hiring profile.")
        status = CompanyStatus.PENDING if self.require_approval else CompanyStatus.APPROVED
        return self.companies.create_for(Company(status=status, **fields), owner)

    def update(self, company_id: int, owner: User, **fields) -> Company:
        company = self.companies.get(company_id)
        if company is None:
            raise NotFound("Company not found.")
        if owner.company_id != company.id:
            raise PermissionDenied()
        # A rejected company must be reviewed again. With approval on, so must a rename.
        renamed = self.require_approval and fields["name"] != company.name
        if renamed or company.status == CompanyStatus.REJECTED:
            company.status = CompanyStatus.PENDING
        for name, value in fields.items():
            setattr(company, name, value)
        return self.companies.save(company)

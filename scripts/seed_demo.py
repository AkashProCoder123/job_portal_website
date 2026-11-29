"""Fill an empty database with sample data for the demo:  python -m scripts.seed_demo

The accounts and their shared password below are for local demonstration only.
Delete the data folder before using the site with real people.
"""
from datetime import date, datetime, timedelta

from app.config import Settings, get_settings
from app.database import make_session_factory
from app.models import Company, CompanyStatus, Job, JobStatus, JobType, Role, SeekerProfile, User
from app.repositories import UserRepository
from app.services.auth_service import hash_password
from app.services.files import ResumeStorage

DEMO_PASSWORD = "demo-pass-123"
ADMIN_EMAIL = "admin@example.com"
POSTER_EMAIL = "nusrat@example.com"
SEEKER_EMAIL = "rahim@example.com"
SAMPLE_PDF = b"%PDF-1.4\n1 0 obj<</Type/Catalog>>endobj\ntrailer<</Root 1 0 R>>\n%%EOF\n"

COMPANIES = [
    ("Nusrat Jahan", POSTER_EMAIL, "Padma Software", "Dhaka",
     "A small team building web applications for local businesses."),
    ("Tanvir Hasan", "tanvir@example.com", "Meghna Design Studio", "Chattogram",
     "A design studio for brands, websites and mobile screens."),
]
JOBS = [
    (0, "Junior Python Developer", "Python, FastAPI, SQL", "Dhaka", JobType.FULL_TIME, 40000,
     "Build and test web services. You will work with a senior developer and review code together."),
    (0, "QA Engineer", "Testing, Selenium, Python", "Dhaka", JobType.FULL_TIME, 38000,
     "Write test cases and automate browser tests for our customer projects."),
    (1, "UI Designer", "Figma, HTML, CSS", "Chattogram", JobType.CONTRACT, 35000,
     "Design clear and friendly screens for web and mobile products."),
    (0, "Web Development Intern", "HTML, CSS, JavaScript", "Remote", JobType.INTERNSHIP, 12000,
     "A three month internship for students who want to learn front-end development."),
]


def seed(settings: Settings) -> bool:
    """Add the sample data. Does nothing if the database already has users."""
    storage = ResumeStorage(settings.resume_dir)
    with make_session_factory(settings.database_url)() as session:
        if UserRepository(session).count():
            return False
        password_hash = hash_password(DEMO_PASSWORD)

        def member(name, email, **extra):
            return User(name=name, email=email, password_hash=password_hash, role=Role.MEMBER, **extra)

        session.add(User(name="Site Admin", email=ADMIN_EMAIL, password_hash=password_hash, role=Role.ADMIN))
        companies = []
        for owner_name, email, company_name, location, description in COMPANIES:
            company = Company(name=company_name, location=location, description=description,
                              status=CompanyStatus.APPROVED)
            session.add(member(owner_name, email, company=company, profile=SeekerProfile()))
            companies.append(company)
        resume = storage.save("sample.pdf", SAMPLE_PDF)
        session.add(member("Rahim Uddin", SEEKER_EMAIL, profile=SeekerProfile(
            headline="Computer science student", skills="Python, SQL, HTML",
            experience="Two course projects.", location="Dhaka", resume_path=resume)))
        for age, (owner, title, skills, location, job_type, salary, description) in enumerate(JOBS):
            session.add(Job(company=companies[owner], title=title, skills=skills, location=location,
                            type=job_type, salary=salary, description=description,
                            deadline=date.today() + timedelta(days=45), status=JobStatus.OPEN,
                            created_at=datetime.now() - timedelta(days=age)))
        session.commit()
    return True


if __name__ == "__main__":
    if seed(get_settings()):
        print(f"Sample data added. Accounts: {ADMIN_EMAIL}, {POSTER_EMAIL}, {SEEKER_EMAIL}")
        print("The demo password is DEMO_PASSWORD in scripts/seed_demo.py")
    else:
        print("The database already has users, so nothing was added.")

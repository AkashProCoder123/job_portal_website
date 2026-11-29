"""Create an administrator account:  python -m scripts.create_admin"""
from getpass import getpass

from app.config import get_settings
from app.database import make_session_factory
from app.models import Role, User
from app.repositories import UserRepository
from app.services.auth_service import hash_password


def main() -> None:
    settings = get_settings()
    name = input("Admin name: ").strip()
    email = input("Admin email: ").strip().lower()
    password = getpass("Password (8 characters or more): ")
    if not name or "@" not in email or len(password) < 8:
        raise SystemExit("Name, a valid email and a password of 8+ characters are required.")
    if password != getpass("Repeat the password: "):
        raise SystemExit("The passwords do not match.")
    with make_session_factory(settings.database_url)() as session:
        users = UserRepository(session)
        if users.get_by_email(email):
            raise SystemExit("An account with this email already exists.")
        users.save(User(name=name, email=email, password_hash=hash_password(password), role=Role.ADMIN))
    print("Administrator created.")


if __name__ == "__main__":
    main()

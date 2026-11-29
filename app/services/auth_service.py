"""Registration, passwords and login limits."""
import time

from argon2 import PasswordHasher
from argon2.exceptions import Argon2Error, InvalidHashError

from app.errors import Conflict, InvalidCredentials, PermissionDenied, TooManyAttempts
from app.models import Role, SeekerProfile, User

hasher = PasswordHasher()


def hash_password(password: str) -> str:
    return hasher.hash(password)


def verify_password(password_hash: str, password: str) -> bool:
    try:
        return hasher.verify(password_hash, password)
    except (Argon2Error, InvalidHashError):
        return False


class LoginLimiter:
    """Blocks an email address after too many failed logins. Kept in memory."""

    def __init__(self, max_failures: int = 5, window_seconds: int = 900, clock=time.monotonic):
        self.max_failures = max_failures
        self.window = window_seconds
        self.clock = clock
        self.failures: dict[str, list[float]] = {}

    def _recent(self, key: str) -> list[float]:
        cutoff = self.clock() - self.window
        recent = [moment for moment in self.failures.get(key, []) if moment > cutoff]
        if recent:
            self.failures[key] = recent
        else:
            self.failures.pop(key, None)
        return recent

    def check(self, key: str) -> None:
        if len(self._recent(key)) >= self.max_failures:
            raise TooManyAttempts()

    def record_failure(self, key: str) -> None:
        self._recent(key)
        self.failures.setdefault(key, []).append(self.clock())

    def reset(self, key: str) -> None:
        self.failures.pop(key, None)


class AuthService:
    def __init__(self, users, limiter: LoginLimiter):
        self.users = users
        self.limiter = limiter

    def register(self, name: str, email: str, password: str) -> User:
        """Public sign-up always creates a member. Admins are made with a script."""
        email = email.strip().lower()
        if self.users.get_by_email(email):
            raise Conflict("An account with this email already exists.")
        user = User(name=name.strip(), email=email, password_hash=hash_password(password),
                    role=Role.MEMBER, is_active=True)
        user.profile = SeekerProfile()
        return self.users.save(user)

    def authenticate(self, email: str, password: str) -> User:
        email = email.strip().lower()
        self.limiter.check(email)
        user = self.users.get_by_email(email)
        if user is None or not verify_password(user.password_hash, password):
            self.limiter.record_failure(email)
            raise InvalidCredentials()
        if not user.is_active:
            raise PermissionDenied("This account has been blocked by the administrator.")
        self.limiter.reset(email)
        return user

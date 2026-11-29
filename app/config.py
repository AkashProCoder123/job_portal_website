"""Settings, read from environment variables and an optional .env file."""
import os
import secrets
from dataclasses import dataclass
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent


def load_env_file(path: Path) -> None:
    """Load KEY=value lines into the environment without overriding existing ones."""
    if not path.exists():
        return
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))


@dataclass
class Settings:
    data_dir: Path
    secret_key: str
    cookie_secure: bool = False
    require_company_approval: bool = False
    session_hours: int = 8
    smtp_host: str = ""
    smtp_port: int = 587
    smtp_user: str = ""
    smtp_password: str = ""
    smtp_sender: str = "no-reply@example.com"

    @property
    def database_url(self) -> str:
        return f"sqlite:///{(self.data_dir / 'jobportal.db').as_posix()}"

    @property
    def resume_dir(self) -> Path:
        return self.data_dir / "resumes"


def _secret_key(data_dir: Path) -> str:
    """Use SECRET_KEY if set, otherwise create one once and keep it in the data folder."""
    if os.environ.get("SECRET_KEY"):
        return os.environ["SECRET_KEY"]
    key_file = data_dir / "secret.key"
    if not key_file.exists():
        key_file.write_text(secrets.token_hex(32), encoding="utf-8")
    return key_file.read_text(encoding="utf-8").strip()


def get_settings() -> Settings:
    load_env_file(BASE_DIR / ".env")
    data_dir = Path(os.environ.get("DATA_DIR") or BASE_DIR / "data")
    data_dir.mkdir(parents=True, exist_ok=True)
    return Settings(
        data_dir=data_dir,
        secret_key=_secret_key(data_dir),
        cookie_secure=os.environ.get("COOKIE_SECURE", "false").lower() == "true",
        require_company_approval=os.environ.get("REQUIRE_COMPANY_APPROVAL", "false").lower() == "true",
        smtp_host=os.environ.get("SMTP_HOST", ""),
        smtp_port=int(os.environ.get("SMTP_PORT") or 587),
        smtp_user=os.environ.get("SMTP_USER", ""),
        smtp_password=os.environ.get("SMTP_PASSWORD", ""),
        smtp_sender=os.environ.get("SMTP_SENDER") or "no-reply@example.com",
    )

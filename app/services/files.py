"""Resume files: PDF only, size limit, random names, kept outside the public folder."""
import shutil
import uuid
from pathlib import Path

from app.errors import InvalidInput, NotFound

MAX_RESUME_BYTES = 2 * 1024 * 1024


class ResumeStorage:
    def __init__(self, folder: Path):
        self.folder = Path(folder)
        self.folder.mkdir(parents=True, exist_ok=True)

    def save(self, filename: str, content: bytes) -> str:
        """Check the upload and store it. Returns the new random file name."""
        if not filename.lower().endswith(".pdf"):
            raise InvalidInput("The resume must be a PDF file.")
        if len(content) > MAX_RESUME_BYTES:
            raise InvalidInput("The resume must be 2 MB or smaller.")
        if not content.startswith(b"%PDF-") or b"%%EOF" not in content[-2048:]:
            raise InvalidInput("This file is not a valid PDF.")
        name = self._new_name()
        (self.folder / name).write_bytes(content)
        return name

    def copy(self, name: str) -> str:
        new_name = self._new_name()
        shutil.copyfile(self.path(name), self.folder / new_name)
        return new_name

    def path(self, name: str) -> Path:
        path = self.folder / Path(name).name
        if not path.is_file():
            raise NotFound("The resume file was not found.")
        return path

    def delete(self, name: str) -> None:
        (self.folder / Path(name).name).unlink(missing_ok=True)

    @staticmethod
    def _new_name() -> str:
        return f"{uuid.uuid4().hex}.pdf"

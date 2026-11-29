from app.models import SeekerProfile, User


class ProfileService:
    def __init__(self, users, storage):
        self.users = users
        self.storage = storage

    def get(self, seeker: User) -> SeekerProfile:
        profile = self.users.get_profile(seeker.id)
        if profile is None:
            profile = self.users.save(SeekerProfile(user_id=seeker.id))
        return profile

    def update(self, seeker: User, **fields) -> SeekerProfile:
        profile = self.get(seeker)
        for name in ("headline", "skills", "experience", "location"):
            setattr(profile, name, fields[name].strip())
        return self.users.save(profile)

    def upload_resume(self, seeker: User, filename: str, content: bytes) -> SeekerProfile:
        profile = self.get(seeker)
        old = profile.resume_path
        profile.resume_path = self.storage.save(filename, content)
        self.users.save(profile)
        if old:
            self.storage.delete(old)
        return profile

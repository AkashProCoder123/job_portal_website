from sqlalchemy.orm import Session


class Repository:
    def __init__(self, session: Session):
        self.session = session

    def save(self, entity):
        """Insert or update one row and commit it."""
        self.session.add(entity)
        try:
            self.session.commit()
        except Exception:
            self.session.rollback()
            raise
        return entity

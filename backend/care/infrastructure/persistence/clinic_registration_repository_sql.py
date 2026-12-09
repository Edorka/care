from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from care.domain.clinic import Clinic, ClinicLocal
from care.domain.user import EmailAlreadyExists, User
from care.infrastructure.persistence.models import clinic_to_model, local_to_model, user_to_model


class SqlClinicRegistrationRepository:
    def __init__(self, session: Session) -> None:
        self.session = session

    def add(self, clinic: Clinic, local: ClinicLocal, owner: User) -> None:
        self.session.add(clinic_to_model(clinic))
        self.session.add(local_to_model(local))
        self.session.add(user_to_model(owner))
        try:
            self.session.flush()
        except IntegrityError as error:
            self.session.rollback()
            if "uq_users_email" not in str(error.orig) and "users.email" not in str(error.orig):
                raise
            raise EmailAlreadyExists() from None
        self.session.commit()

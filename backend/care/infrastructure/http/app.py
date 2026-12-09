from uuid import UUID

from fastapi import Depends, FastAPI, Request, Response, status
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session, sessionmaker

from care.application import clinic_use_cases as use_cases
from care.application.registration_use_cases import register_clinic
from care.domain.clinic import (
    ClinicNotFound,
    EmptyName,
    InvalidBrandColor,
    InvalidTelephone,
    LocalNotFound,
)
from care.domain.user import EmailAlreadyExists, InvalidEmail, InvalidPassword
from care.infrastructure.http.i18n import resolve_locale, translate
from care.infrastructure.http.origins import allowed_origin_from_env
from care.infrastructure.http.schemas import (
    ClinicCreate,
    ClinicOut,
    ClinicRegister,
    ClinicUpdate,
    LocalCreate,
    LocalOut,
    LocalUpdate,
    RegistrationOut,
)
from care.infrastructure.persistence.clinic_registration_repository_sql import SqlClinicRegistrationRepository
from care.infrastructure.persistence.clinic_repository_sql import (
    SqlClinicLocalRepository,
    SqlClinicRepository,
)
from care.infrastructure.persistence.database import (
    build_engine,
    build_session_factory,
    database_url_from_env,
)
from care.infrastructure.persistence.user_repository_sql import ScryptPasswordHasher

ERROR_MESSAGE_IDS: dict[type[Exception], tuple[int, str]] = {
    ClinicNotFound: (status.HTTP_404_NOT_FOUND, "clinic_not_found"),
    LocalNotFound: (status.HTTP_404_NOT_FOUND, "local_not_found"),
    InvalidBrandColor: (status.HTTP_422_UNPROCESSABLE_CONTENT, "invalid_brand_color"),
    InvalidTelephone: (status.HTTP_422_UNPROCESSABLE_CONTENT, "invalid_telephone"),
    EmptyName: (status.HTTP_422_UNPROCESSABLE_CONTENT, "empty_name"),
    InvalidEmail: (status.HTTP_422_UNPROCESSABLE_CONTENT, "invalid_email"),
    InvalidPassword: (status.HTTP_422_UNPROCESSABLE_CONTENT, "invalid_password"),
    EmailAlreadyExists: (status.HTTP_409_CONFLICT, "email_already_exists"),
}


def localized_error(request: Request, status_code: int, message_id: str) -> JSONResponse:
    locale = resolve_locale(request.headers.get("accept-language"))
    return JSONResponse(
        status_code=status_code,
        content={"message_id": message_id, "detail": translate(message_id, locale)},
    )


def structural_error(exc: RequestValidationError) -> JSONResponse:
    detail = [{"loc": error["loc"], "type": error["type"]} for error in exc.errors()]
    return JSONResponse(status_code=status.HTTP_422_UNPROCESSABLE_CONTENT, content={"detail": detail})


def build_app(session_factory: sessionmaker[Session], allowed_origin: str) -> FastAPI:
    app = FastAPI(title="Care")
    app.add_middleware(
        CORSMiddleware,
        allow_origins=[allowed_origin],
        allow_methods=["*"],
        allow_headers=["*"],
    )

    def session_dependency():
        with session_factory() as session:
            yield session

    session_dependency = Depends(session_dependency)

    for error_type, (status_code, message_id) in ERROR_MESSAGE_IDS.items():
        def handler(request: Request, _exc: Exception, status_code=status_code, message_id=message_id) -> JSONResponse:
            return localized_error(request, status_code, message_id)
        app.add_exception_handler(error_type, handler)

    @app.exception_handler(RequestValidationError)
    async def request_validation_handler(_request: Request, exc: RequestValidationError) -> JSONResponse:
        return structural_error(exc)

    @app.post("/clinics", response_model=ClinicOut, status_code=status.HTTP_201_CREATED)
    def create_clinic(payload: ClinicCreate, session: Session = session_dependency) -> ClinicOut:
        return use_cases.create_clinic(SqlClinicRepository(session), payload.name, payload.brand_color)

    @app.post("/clinics/register", response_model=RegistrationOut, status_code=status.HTTP_201_CREATED)
    def register(payload: ClinicRegister, session: Session = session_dependency) -> RegistrationOut:
        result = register_clinic(
            SqlClinicRegistrationRepository(session),
            ScryptPasswordHasher(),
            payload.clinic.name,
            payload.clinic.brand_color,
            payload.local.name,
            payload.local.telephone,
            payload.owner.name,
            payload.owner.surname,
            payload.owner.email,
            payload.owner.password,
        )
        return RegistrationOut(clinic_id=result.clinic.id, local_id=result.local.id, owner_id=result.owner.id)

    @app.get("/clinics", response_model=list[ClinicOut])
    def list_clinics(session: Session = session_dependency) -> list[ClinicOut]:
        return use_cases.list_clinics(SqlClinicRepository(session))

    @app.get("/clinics/{clinic_id}", response_model=ClinicOut)
    def get_clinic(clinic_id: UUID, session: Session = session_dependency) -> ClinicOut:
        return use_cases.get_clinic(SqlClinicRepository(session), clinic_id)

    @app.patch("/clinics/{clinic_id}", response_model=ClinicOut)
    def update_clinic(clinic_id: UUID, payload: ClinicUpdate, session: Session = session_dependency) -> ClinicOut:
        return use_cases.update_clinic(SqlClinicRepository(session), clinic_id, payload.name, payload.brand_color)

    @app.delete("/clinics/{clinic_id}", status_code=status.HTTP_204_NO_CONTENT)
    def delete_clinic(clinic_id: UUID, session: Session = session_dependency) -> Response:
        use_cases.delete_clinic(SqlClinicRepository(session), clinic_id)
        return Response(status_code=status.HTTP_204_NO_CONTENT)

    @app.post("/clinics/{clinic_id}/locals", response_model=LocalOut, status_code=status.HTTP_201_CREATED)
    def add_local(clinic_id: UUID, payload: LocalCreate, session: Session = session_dependency) -> LocalOut:
        return use_cases.add_local(SqlClinicRepository(session), SqlClinicLocalRepository(session), clinic_id, payload.name, payload.telephone)

    @app.get("/clinics/{clinic_id}/locals", response_model=list[LocalOut])
    def list_locals(clinic_id: UUID, session: Session = session_dependency) -> list[LocalOut]:
        return use_cases.list_locals(SqlClinicRepository(session), SqlClinicLocalRepository(session), clinic_id)

    @app.get("/clinics/{clinic_id}/locals/{local_id}", response_model=LocalOut)
    def get_local(clinic_id: UUID, local_id: UUID, session: Session = session_dependency) -> LocalOut:
        return use_cases.get_local(SqlClinicLocalRepository(session), clinic_id, local_id)

    @app.patch("/clinics/{clinic_id}/locals/{local_id}", response_model=LocalOut)
    def update_local(clinic_id: UUID, local_id: UUID, payload: LocalUpdate, session: Session = session_dependency) -> LocalOut:
        return use_cases.update_local(SqlClinicLocalRepository(session), clinic_id, local_id, payload.name, payload.telephone)

    @app.delete("/clinics/{clinic_id}/locals/{local_id}", status_code=status.HTTP_204_NO_CONTENT)
    def delete_local(clinic_id: UUID, local_id: UUID, session: Session = session_dependency) -> Response:
        use_cases.delete_local(SqlClinicLocalRepository(session), clinic_id, local_id)
        return Response(status_code=status.HTTP_204_NO_CONTENT)

    return app


session_factory = build_session_factory(build_engine(database_url_from_env()))
app = build_app(session_factory, allowed_origin_from_env())

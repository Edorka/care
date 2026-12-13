from datetime import date
from uuid import UUID

from fastapi import Depends, FastAPI, Request, Response, status
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session, sessionmaker

from care.application import catalog_use_cases as catalog
from care.application import clinic_use_cases as use_cases
from care.application.appointment_use_cases import (
    add_appointment,
    delete_appointment,
    get_appointment,
    list_appointments,
    update_appointment,
)
from care.application.catalog_use_cases import (
    list_consumptions,
    parse_scan,
    register_consumption,
)
from care.application.login_use_cases import login, refresh
from care.application.ports import Principal, TokenService
from care.application.registration_use_cases import register_clinic
from care.domain.appointment import (
    AppointmentConflict,
    AppointmentNotFound,
    InvalidAppointmentStart,
)
from care.domain.clinic import (
    ClinicNotFound,
    ClinicLocal,
    EmptyName,
    InvalidAddress,
    InvalidBrandColor,
    InvalidTelephone,
    LocalNotFound,
)
from care.domain.clinic_catalog import (
    BatchExists,
    ClinicalRecordNumberExists,
    ConsumptionAlreadyUsed,
    EmptyCode,
    InsufficientUnits,
    InvalidClinicalRecordNumber,
    InvalidDuration,
    InvalidGs1,
    InvalidResourceCategory,
    InvalidResourceDates,
    InvalidSpecialty,
    InvalidUnits,
    PatientNotFound,
    ProcedureCodeExists,
    ProcedureNotFound,
    ResourceNotFound,
    RoomCodeExists,
    RoomNotFound,
    WorkerNotFound,
)
from care.domain.user import (
    EmailAlreadyExists,
    Forbidden,
    InvalidCredentials,
    InvalidEmail,
    InvalidPassword,
    InvalidToken,
    Role,
)
from care.infrastructure.auth.jwt import PyJwtTokenService, jwt_secret_from_env
from care.infrastructure.http.i18n import resolve_locale, translate
from care.infrastructure.http.origins import allowed_origin_from_env
from care.infrastructure.http.schemas import (
    AppointmentCreate,
    AppointmentOut,
    AppointmentUpdate,
    ClinicOut,
    ClinicRegister,
    ClinicUpdate,
    ConsumptionOut,
    ConsumptionUseIn,
    Gs1ScanIn,
    Gs1ScanOut,
    LocalCreate,
    LocalOut,
    LocalUpdate,
    LoginIn,
    PatientCreate,
    PatientOut,
    PatientUpdate,
    ProcedureTypeCreate,
    ProcedureTypeOut,
    ProcedureTypeUpdate,
    RefreshIn,
    RegistrationOut,
    ResourceCreate,
    ResourceOut,
    ResourceUpdate,
    RoomCapabilitiesOut,
    RoomCapabilitiesUpdate,
    RoomCreate,
    RoomOut,
    RoomUpdate,
    TokenOut,
    WorkerCreate,
    WorkerOut,
    WorkerUpdate,
)
from care.infrastructure.persistence.clinic_catalog_repository_sql import (
    SqlAppointmentRepository,
    SqlAuditEventRepository,
    SqlConsumptionRepository,
    SqlPatientRepository,
    SqlProcedureTypeRepository,
    SqlResourceRepository,
    SqlRoomCapabilityRepository,
    SqlRoomRepository,
    SqlWorkerRepository,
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
from care.infrastructure.persistence.user_repository_sql import ScryptPasswordHasher, SqlRefreshTokenDenylist, SqlUserLookup

ERROR_MESSAGE_IDS: dict[type[Exception], tuple[int, str]] = {
    ClinicNotFound: (status.HTTP_404_NOT_FOUND, "clinic_not_found"),
    LocalNotFound: (status.HTTP_404_NOT_FOUND, "local_not_found"),
    InvalidBrandColor: (status.HTTP_422_UNPROCESSABLE_CONTENT, "invalid_brand_color"),
    InvalidTelephone: (status.HTTP_422_UNPROCESSABLE_CONTENT, "invalid_telephone"),
    InvalidAddress: (status.HTTP_422_UNPROCESSABLE_CONTENT, "invalid_address"),
    EmptyName: (status.HTTP_422_UNPROCESSABLE_CONTENT, "empty_name"),
    InvalidEmail: (status.HTTP_422_UNPROCESSABLE_CONTENT, "invalid_email"),
    InvalidPassword: (status.HTTP_422_UNPROCESSABLE_CONTENT, "invalid_password"),
    EmailAlreadyExists: (status.HTTP_409_CONFLICT, "email_already_exists"),
    InvalidCredentials: (status.HTTP_401_UNAUTHORIZED, "invalid_credentials"),
    InvalidToken: (status.HTTP_401_UNAUTHORIZED, "invalid_token"),
    Forbidden: (status.HTTP_403_FORBIDDEN, "forbidden"),
    PatientNotFound: (status.HTTP_404_NOT_FOUND, "patient_not_found"),
    RoomNotFound: (status.HTTP_404_NOT_FOUND, "room_not_found"),
    ResourceNotFound: (status.HTTP_404_NOT_FOUND, "resource_not_found"),
    ProcedureNotFound: (status.HTTP_404_NOT_FOUND, "procedure_not_found"),
    WorkerNotFound: (status.HTTP_404_NOT_FOUND, "worker_not_found"),
    InvalidClinicalRecordNumber: (status.HTTP_422_UNPROCESSABLE_CONTENT, "invalid_clinical_record_number"),
    ClinicalRecordNumberExists: (status.HTTP_409_CONFLICT, "clinical_record_number_exists"),
    RoomCodeExists: (status.HTTP_409_CONFLICT, "room_code_exists"),
    ProcedureCodeExists: (status.HTTP_409_CONFLICT, "procedure_code_exists"),
    BatchExists: (status.HTTP_409_CONFLICT, "batch_exists"),
    InsufficientUnits: (status.HTTP_409_CONFLICT, "insufficient_units"),
    ConsumptionAlreadyUsed: (status.HTTP_409_CONFLICT, "consumption_already_used"),
    InvalidGs1: (status.HTTP_422_UNPROCESSABLE_CONTENT, "invalid_gs1"),
    InvalidUnits: (status.HTTP_422_UNPROCESSABLE_CONTENT, "invalid_units"),
    InvalidResourceDates: (status.HTTP_422_UNPROCESSABLE_CONTENT, "invalid_resource_dates"),
    InvalidResourceCategory: (status.HTTP_422_UNPROCESSABLE_CONTENT, "invalid_resource_category"),
    InvalidSpecialty: (status.HTTP_422_UNPROCESSABLE_CONTENT, "invalid_specialty"),
    InvalidDuration: (status.HTTP_422_UNPROCESSABLE_CONTENT, "invalid_duration"),
    EmptyCode: (status.HTTP_422_UNPROCESSABLE_CONTENT, "empty_code"),
    AppointmentNotFound: (status.HTTP_404_NOT_FOUND, "appointment_not_found"),
    AppointmentConflict: (status.HTTP_409_CONFLICT, "appointment_conflict"),
    InvalidAppointmentStart: (status.HTTP_422_UNPROCESSABLE_CONTENT, "invalid_appointment_start"),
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


class Unauthorized(Exception):
    pass


def build_app(session_factory: sessionmaker[Session], allowed_origin: str, tokens: TokenService) -> FastAPI:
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

    def bearer_token_or_raise(request: Request) -> str:
        header = request.headers.get("authorization", "")
        scheme, _, token = header.partition(" ")
        if scheme.lower() != "bearer" or not token.strip():
            raise Unauthorized()
        return token.strip()

    def authenticated_principal(request: Request, session: Session = session_dependency) -> Principal:
        principal = tokens.verify(bearer_token_or_raise(request), "access")
        user = SqlUserLookup(session).get_by_id(principal.user_id)
        if user is None or not user.is_active:
            raise Unauthorized()
        return principal

    def only_owner(principal: Principal = Depends(authenticated_principal)) -> None:
        if principal.role != Role.OWNER:
            raise Forbidden()

    authenticated = Depends(authenticated_principal)
    owner = Depends(only_owner)

    for error_type, (status_code, message_id) in ERROR_MESSAGE_IDS.items():
        def handler(request: Request, _exc: Exception, status_code=status_code, message_id=message_id) -> JSONResponse:
            return localized_error(request, status_code, message_id)
        app.add_exception_handler(error_type, handler)

    @app.exception_handler(RequestValidationError)
    async def request_validation_handler(_request: Request, exc: RequestValidationError) -> JSONResponse:
        return structural_error(exc)

    @app.exception_handler(Unauthorized)
    def unauthorized_handler(request: Request, _exc: Exception) -> JSONResponse:
        return localized_error(request, status.HTTP_401_UNAUTHORIZED, "unauthorized")

    def resolve_local(url_name: str, session: Session, principal: Principal) -> ClinicLocal:
        return SqlClinicLocalRepository(session).get_by_url_name(principal.clinic_id, url_name)

    def patient_out(patient) -> PatientOut:
        return PatientOut(
            id=patient.id,
            local_id=patient.local_id,
            clinical_record_number=patient.clinical_record_number,
            created_at=patient.created_at.isoformat(),
        )

    def room_out(room) -> RoomOut:
        return RoomOut(id=room.id, local_id=room.local_id, code=room.code, name=room.name, active=room.active)

    def resource_out(resource) -> ResourceOut:
        return ResourceOut(
            id=resource.id,
            local_id=resource.local_id,
            gtin=resource.gtin,
            lot=resource.lot,
            category=resource.category.value,
            production_date=resource.production_date,
            due_date=resource.due_date,
            reception_date=resource.reception_date,
            max_units=resource.max_units,
            units_left=resource.units_left,
            unit=resource.unit.value,
        )

    def consumption_out(consumption) -> ConsumptionOut:
        return ConsumptionOut(
            id=consumption.id,
            appointment_id=consumption.appointment_id,
            resource_id=consumption.resource_id,
            units=consumption.units,
            status=consumption.status.value,
            reserved_at=consumption.reserved_at.isoformat(),
            used_at=None if consumption.used_at is None else consumption.used_at.isoformat(),
        )

    def worker_out(worker) -> WorkerOut:
        return WorkerOut(
            id=worker.id,
            local_id=worker.local_id,
            name=worker.name,
            specialty=worker.specialty.value,
            active=worker.active,
            user_id=worker.user_id,
        )

    def procedure_out(procedure) -> ProcedureTypeOut:
        return ProcedureTypeOut(
            id=procedure.id,
            local_id=procedure.local_id,
            code=procedure.code,
            name=procedure.name,
            duration_minutes=procedure.duration_minutes,
            required_specialties=[value.value for value in procedure.required_specialties],
            required_resource_categories=[value.value for value in procedure.required_resource_categories],
            required_equipment=procedure.required_equipment,
        )

    def appointment_out(appointment) -> AppointmentOut:
        return AppointmentOut(
            id=appointment.id,
            local_id=appointment.local_id,
            patient_id=appointment.patient_id,
            procedure_type_id=appointment.procedure_type_id,
            worker_id=appointment.worker_id,
            room_id=appointment.room_id,
            starts_at=appointment.starts_at.isoformat(),
            duration_minutes=appointment.duration_minutes,
        )

    @app.post("/login", response_model=TokenOut)
    def login_route(payload: LoginIn, session: Session = session_dependency) -> TokenOut:
        return login(SqlUserLookup(session), ScryptPasswordHasher(), tokens, payload.email, payload.password)

    @app.post("/refresh", response_model=TokenOut)
    def refresh_route(payload: RefreshIn, session: Session = session_dependency) -> TokenOut:
        return refresh(tokens, SqlRefreshTokenDenylist(session), payload.refresh_token)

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
            address=payload.local.address,
        )
        return RegistrationOut(
            clinic_id=result.clinic.id,
            local_id=result.local.id,
            owner_id=result.owner.id,
            url_name=result.local.url_name,
        )

    @app.get("/clinic", response_model=ClinicOut)
    def get_clinic(session: Session = session_dependency, principal: Principal = authenticated) -> ClinicOut:
        return use_cases.get_clinic(SqlClinicRepository(session), principal.clinic_id)

    @app.patch("/clinic", response_model=ClinicOut, dependencies=[owner])
    def update_clinic(payload: ClinicUpdate, session: Session = session_dependency, principal: Principal = authenticated) -> ClinicOut:
        return use_cases.update_clinic(SqlClinicRepository(session), principal.clinic_id, payload.name, payload.brand_color)

    @app.delete("/clinic", status_code=status.HTTP_204_NO_CONTENT, dependencies=[owner])
    def delete_clinic(session: Session = session_dependency, principal: Principal = authenticated) -> Response:
        use_cases.delete_clinic(SqlClinicRepository(session), principal.clinic_id)
        return Response(status_code=status.HTTP_204_NO_CONTENT)

    @app.post("/clinic/locals", response_model=LocalOut, status_code=status.HTTP_201_CREATED, dependencies=[owner])
    def add_local(payload: LocalCreate, session: Session = session_dependency, principal: Principal = authenticated) -> LocalOut:
        return use_cases.add_local(
            SqlClinicRepository(session), SqlClinicLocalRepository(session), principal.clinic_id,
            payload.name, payload.telephone, payload.address,
        )

    @app.get("/clinic/locals", response_model=list[LocalOut])
    def list_locals(session: Session = session_dependency, principal: Principal = authenticated) -> list[LocalOut]:
        return use_cases.list_locals(SqlClinicRepository(session), SqlClinicLocalRepository(session), principal.clinic_id)

    @app.get("/clinic/locals/{url_name}", response_model=LocalOut)
    def get_local(url_name: str, session: Session = session_dependency, principal: Principal = authenticated) -> LocalOut:
        return resolve_local(url_name, session, principal)

    @app.patch("/clinic/locals/{url_name}", response_model=LocalOut, dependencies=[owner])
    def update_local(url_name: str, payload: LocalUpdate, session: Session = session_dependency, principal: Principal = authenticated) -> LocalOut:
        local = resolve_local(url_name, session, principal)
        return use_cases.update_local(
            SqlClinicLocalRepository(session), principal.clinic_id, local.id,
            payload.name, payload.telephone, payload.address,
        )

    @app.delete("/clinic/locals/{url_name}", status_code=status.HTTP_204_NO_CONTENT, dependencies=[owner])
    def delete_local(url_name: str, session: Session = session_dependency, principal: Principal = authenticated) -> Response:
        local = resolve_local(url_name, session, principal)
        use_cases.delete_local(SqlClinicLocalRepository(session), principal.clinic_id, local.id)
        return Response(status_code=status.HTTP_204_NO_CONTENT)

    @app.post("/clinic/locals/{url_name}/patients", response_model=PatientOut, status_code=status.HTTP_201_CREATED, dependencies=[owner])
    def add_patient(url_name: str, payload: PatientCreate, session: Session = session_dependency, principal: Principal = authenticated) -> PatientOut:
        local_id = resolve_local(url_name, session, principal).id
        return patient_out(catalog.add_patient(SqlPatientRepository(session), SqlAuditEventRepository(session), principal.user_id, local_id, payload.clinical_record_number))

    @app.get("/clinic/locals/{url_name}/patients", response_model=list[PatientOut])
    def list_patients(url_name: str, session: Session = session_dependency, principal: Principal = authenticated) -> list[PatientOut]:
        local_id = resolve_local(url_name, session, principal).id
        return [patient_out(patient) for patient in catalog.list_patients(SqlPatientRepository(session), SqlAuditEventRepository(session), principal.user_id, local_id)]

    @app.get("/clinic/locals/{url_name}/patients/{patient_id}", response_model=PatientOut)
    def get_patient(url_name: str, patient_id: UUID, session: Session = session_dependency, principal: Principal = authenticated) -> PatientOut:
        local_id = resolve_local(url_name, session, principal).id
        return patient_out(catalog.get_patient(SqlPatientRepository(session), SqlAuditEventRepository(session), principal.user_id, local_id, patient_id))

    @app.patch("/clinic/locals/{url_name}/patients/{patient_id}", response_model=PatientOut, dependencies=[owner])
    def update_patient(url_name: str, patient_id: UUID, payload: PatientUpdate, session: Session = session_dependency, principal: Principal = authenticated) -> PatientOut:
        local_id = resolve_local(url_name, session, principal).id
        return patient_out(catalog.update_patient(SqlPatientRepository(session), SqlAuditEventRepository(session), principal.user_id, local_id, patient_id, payload.clinical_record_number))

    @app.delete("/clinic/locals/{url_name}/patients/{patient_id}", status_code=status.HTTP_204_NO_CONTENT, dependencies=[owner])
    def delete_patient(url_name: str, patient_id: UUID, session: Session = session_dependency, principal: Principal = authenticated) -> Response:
        local_id = resolve_local(url_name, session, principal).id
        catalog.delete_patient(SqlPatientRepository(session), SqlAuditEventRepository(session), principal.user_id, local_id, patient_id)
        return Response(status_code=status.HTTP_204_NO_CONTENT)

    @app.post("/clinic/locals/{url_name}/rooms", response_model=RoomOut, status_code=status.HTTP_201_CREATED, dependencies=[owner])
    def add_room(url_name: str, payload: RoomCreate, session: Session = session_dependency, principal: Principal = authenticated) -> RoomOut:
        local_id = resolve_local(url_name, session, principal).id
        return room_out(catalog.add_room(SqlRoomRepository(session), local_id, payload.code, payload.name))

    @app.get("/clinic/locals/{url_name}/rooms", response_model=list[RoomOut])
    def list_rooms(url_name: str, session: Session = session_dependency, principal: Principal = authenticated) -> list[RoomOut]:
        local_id = resolve_local(url_name, session, principal).id
        return [room_out(room) for room in catalog.list_rooms(SqlRoomRepository(session), local_id)]

    @app.get("/clinic/locals/{url_name}/rooms/{room_id}", response_model=RoomOut)
    def get_room(url_name: str, room_id: UUID, session: Session = session_dependency, principal: Principal = authenticated) -> RoomOut:
        local_id = resolve_local(url_name, session, principal).id
        return room_out(catalog.get_room(SqlRoomRepository(session), local_id, room_id))

    @app.patch("/clinic/locals/{url_name}/rooms/{room_id}", response_model=RoomOut, dependencies=[owner])
    def update_room(url_name: str, room_id: UUID, payload: RoomUpdate, session: Session = session_dependency, principal: Principal = authenticated) -> RoomOut:
        local_id = resolve_local(url_name, session, principal).id
        return room_out(catalog.update_room(SqlRoomRepository(session), local_id, room_id, payload.code, payload.name, payload.active))

    @app.delete("/clinic/locals/{url_name}/rooms/{room_id}", status_code=status.HTTP_204_NO_CONTENT, dependencies=[owner])
    def delete_room(url_name: str, room_id: UUID, session: Session = session_dependency, principal: Principal = authenticated) -> Response:
        local_id = resolve_local(url_name, session, principal).id
        catalog.delete_room(SqlRoomRepository(session), local_id, room_id)
        return Response(status_code=status.HTTP_204_NO_CONTENT)

    @app.get("/clinic/locals/{url_name}/rooms/{room_id}/capabilities", response_model=RoomCapabilitiesOut)
    def list_room_capabilities(url_name: str, room_id: UUID, session: Session = session_dependency, principal: Principal = authenticated) -> RoomCapabilitiesOut:
        local_id = resolve_local(url_name, session, principal).id
        capabilities = catalog.list_room_capabilities(SqlRoomCapabilityRepository(session), SqlRoomRepository(session), local_id, room_id)
        return RoomCapabilitiesOut(procedure_type_ids=[item.procedure_type_id for item in capabilities])

    @app.put("/clinic/locals/{url_name}/rooms/{room_id}/capabilities", response_model=RoomCapabilitiesOut, dependencies=[owner])
    def replace_room_capabilities(url_name: str, room_id: UUID, payload: RoomCapabilitiesUpdate, session: Session = session_dependency, principal: Principal = authenticated) -> RoomCapabilitiesOut:
        local_id = resolve_local(url_name, session, principal).id
        capabilities = catalog.replace_room_capabilities(
            SqlRoomCapabilityRepository(session), SqlRoomRepository(session), SqlProcedureTypeRepository(session),
            local_id, room_id, payload.procedure_type_ids,
        )
        return RoomCapabilitiesOut(procedure_type_ids=[item.procedure_type_id for item in capabilities])

    @app.post("/clinic/locals/{url_name}/resources/scan", response_model=Gs1ScanOut)
    def scan_resource(url_name: str, payload: Gs1ScanIn, session: Session = session_dependency, principal: Principal = authenticated) -> Gs1ScanOut:
        resolve_local(url_name, session, principal)
        parsed = parse_scan(payload.raw)
        return Gs1ScanOut(gtin=parsed.gtin, lot=parsed.lot, production_date=parsed.production_date, due_date=parsed.due_date)

    @app.post("/clinic/locals/{url_name}/resources", response_model=ResourceOut, status_code=status.HTTP_201_CREATED, dependencies=[owner])
    def add_resource(url_name: str, payload: ResourceCreate, session: Session = session_dependency, principal: Principal = authenticated) -> ResourceOut:
        local_id = resolve_local(url_name, session, principal).id
        return resource_out(catalog.add_resource(
            SqlResourceRepository(session), SqlAuditEventRepository(session), principal.user_id, local_id,
            payload.gtin, payload.lot, payload.category, payload.production_date, payload.due_date,
            payload.reception_date, payload.max_units, payload.unit,
        ))

    @app.get("/clinic/locals/{url_name}/resources", response_model=list[ResourceOut])
    def list_resources(url_name: str, session: Session = session_dependency, principal: Principal = authenticated) -> list[ResourceOut]:
        local_id = resolve_local(url_name, session, principal).id
        return [resource_out(resource) for resource in catalog.list_resources(SqlResourceRepository(session), SqlAuditEventRepository(session), principal.user_id, local_id)]

    @app.get("/clinic/locals/{url_name}/resources/{resource_id}", response_model=ResourceOut)
    def get_resource(url_name: str, resource_id: UUID, session: Session = session_dependency, principal: Principal = authenticated) -> ResourceOut:
        local_id = resolve_local(url_name, session, principal).id
        return resource_out(catalog.get_resource(SqlResourceRepository(session), SqlAuditEventRepository(session), principal.user_id, local_id, resource_id))

    @app.patch("/clinic/locals/{url_name}/resources/{resource_id}", response_model=ResourceOut, dependencies=[owner])
    def update_resource(url_name: str, resource_id: UUID, payload: ResourceUpdate, session: Session = session_dependency, principal: Principal = authenticated) -> ResourceOut:
        local_id = resolve_local(url_name, session, principal).id
        return resource_out(catalog.update_resource(
            SqlResourceRepository(session), SqlAuditEventRepository(session), principal.user_id, local_id, resource_id,
            payload.gtin, payload.lot, payload.category, payload.production_date, payload.due_date,
            payload.reception_date, payload.max_units, payload.unit,
        ))

    @app.delete("/clinic/locals/{url_name}/resources/{resource_id}", status_code=status.HTTP_204_NO_CONTENT, dependencies=[owner])
    def delete_resource(url_name: str, resource_id: UUID, session: Session = session_dependency, principal: Principal = authenticated) -> Response:
        local_id = resolve_local(url_name, session, principal).id
        catalog.delete_resource(SqlResourceRepository(session), SqlAuditEventRepository(session), principal.user_id, local_id, resource_id)
        return Response(status_code=status.HTTP_204_NO_CONTENT)

    @app.post("/clinic/locals/{url_name}/workers", response_model=WorkerOut, status_code=status.HTTP_201_CREATED, dependencies=[owner])
    def add_worker(url_name: str, payload: WorkerCreate, session: Session = session_dependency, principal: Principal = authenticated) -> WorkerOut:
        local_id = resolve_local(url_name, session, principal).id
        return worker_out(catalog.add_worker(SqlWorkerRepository(session), local_id, payload.name, payload.specialty, payload.user_id))

    @app.get("/clinic/locals/{url_name}/workers", response_model=list[WorkerOut])
    def list_workers(url_name: str, session: Session = session_dependency, principal: Principal = authenticated) -> list[WorkerOut]:
        local_id = resolve_local(url_name, session, principal).id
        return [worker_out(worker) for worker in catalog.list_workers(SqlWorkerRepository(session), local_id)]

    @app.get("/clinic/locals/{url_name}/workers/{worker_id}", response_model=WorkerOut)
    def get_worker(url_name: str, worker_id: UUID, session: Session = session_dependency, principal: Principal = authenticated) -> WorkerOut:
        local_id = resolve_local(url_name, session, principal).id
        return worker_out(catalog.get_worker(SqlWorkerRepository(session), local_id, worker_id))

    @app.patch("/clinic/locals/{url_name}/workers/{worker_id}", response_model=WorkerOut, dependencies=[owner])
    def update_worker(url_name: str, worker_id: UUID, payload: WorkerUpdate, session: Session = session_dependency, principal: Principal = authenticated) -> WorkerOut:
        local_id = resolve_local(url_name, session, principal).id
        return worker_out(catalog.update_worker(SqlWorkerRepository(session), local_id, worker_id, payload.name, payload.specialty, payload.active, payload.user_id))

    @app.delete("/clinic/locals/{url_name}/workers/{worker_id}", status_code=status.HTTP_204_NO_CONTENT, dependencies=[owner])
    def delete_worker(url_name: str, worker_id: UUID, session: Session = session_dependency, principal: Principal = authenticated) -> Response:
        local_id = resolve_local(url_name, session, principal).id
        catalog.delete_worker(SqlWorkerRepository(session), local_id, worker_id)
        return Response(status_code=status.HTTP_204_NO_CONTENT)

    @app.post("/clinic/locals/{url_name}/procedure-types", response_model=ProcedureTypeOut, status_code=status.HTTP_201_CREATED, dependencies=[owner])
    def add_procedure(url_name: str, payload: ProcedureTypeCreate, session: Session = session_dependency, principal: Principal = authenticated) -> ProcedureTypeOut:
        local_id = resolve_local(url_name, session, principal).id
        return procedure_out(catalog.add_procedure(SqlProcedureTypeRepository(session), local_id, payload.code, payload.name, payload.duration_minutes, payload.required_specialties, payload.required_resource_categories, payload.required_equipment))

    @app.get("/clinic/locals/{url_name}/procedure-types", response_model=list[ProcedureTypeOut])
    def list_procedures(url_name: str, session: Session = session_dependency, principal: Principal = authenticated) -> list[ProcedureTypeOut]:
        local_id = resolve_local(url_name, session, principal).id
        return [procedure_out(procedure) for procedure in catalog.list_procedures(SqlProcedureTypeRepository(session), local_id)]

    @app.get("/clinic/locals/{url_name}/procedure-types/{procedure_id}", response_model=ProcedureTypeOut)
    def get_procedure(url_name: str, procedure_id: UUID, session: Session = session_dependency, principal: Principal = authenticated) -> ProcedureTypeOut:
        local_id = resolve_local(url_name, session, principal).id
        return procedure_out(catalog.get_procedure(SqlProcedureTypeRepository(session), local_id, procedure_id))

    @app.patch("/clinic/locals/{url_name}/procedure-types/{procedure_id}", response_model=ProcedureTypeOut, dependencies=[owner])
    def update_procedure(url_name: str, procedure_id: UUID, payload: ProcedureTypeUpdate, session: Session = session_dependency, principal: Principal = authenticated) -> ProcedureTypeOut:
        local_id = resolve_local(url_name, session, principal).id
        return procedure_out(catalog.update_procedure(SqlProcedureTypeRepository(session), local_id, procedure_id, payload.code, payload.name, payload.duration_minutes, payload.required_specialties, payload.required_resource_categories, payload.required_equipment))

    @app.delete("/clinic/locals/{url_name}/procedure-types/{procedure_id}", status_code=status.HTTP_204_NO_CONTENT, dependencies=[owner])
    def delete_procedure(url_name: str, procedure_id: UUID, session: Session = session_dependency, principal: Principal = authenticated) -> Response:
        local_id = resolve_local(url_name, session, principal).id
        catalog.delete_procedure(SqlProcedureTypeRepository(session), local_id, procedure_id)
        return Response(status_code=status.HTTP_204_NO_CONTENT)

    @app.post("/clinic/locals/{url_name}/appointments", response_model=AppointmentOut, status_code=status.HTTP_201_CREATED, dependencies=[owner])
    def create_appointment(url_name: str, payload: AppointmentCreate, session: Session = session_dependency, principal: Principal = authenticated) -> AppointmentOut:
        local_id = resolve_local(url_name, session, principal).id
        return appointment_out(add_appointment(
            SqlAppointmentRepository(session), SqlPatientRepository(session), SqlProcedureTypeRepository(session),
            SqlWorkerRepository(session), SqlRoomRepository(session), SqlAuditEventRepository(session),
            principal.user_id, local_id, payload.patient_id, payload.procedure_type_id,
            payload.worker_id, payload.room_id, payload.starts_at, payload.duration_minutes,
            SqlResourceRepository(session), SqlConsumptionRepository(session),
            [item.model_dump() for item in payload.allocations],
        ))

    @app.get("/clinic/locals/{url_name}/appointments", response_model=list[AppointmentOut])
    def list_appointments_route(url_name: str, date: date | None = None, session: Session = session_dependency, principal: Principal = authenticated) -> list[AppointmentOut]:
        local_id = resolve_local(url_name, session, principal).id
        return [appointment_out(item) for item in list_appointments(
            SqlAppointmentRepository(session), SqlAuditEventRepository(session), principal.user_id, local_id, date,
        )]

    @app.get("/clinic/locals/{url_name}/appointments/{appointment_id}", response_model=AppointmentOut)
    def get_appointment_route(url_name: str, appointment_id: UUID, session: Session = session_dependency, principal: Principal = authenticated) -> AppointmentOut:
        local_id = resolve_local(url_name, session, principal).id
        return appointment_out(get_appointment(
            SqlAppointmentRepository(session), SqlAuditEventRepository(session), principal.user_id, local_id, appointment_id,
        ))

    @app.patch("/clinic/locals/{url_name}/appointments/{appointment_id}", response_model=AppointmentOut, dependencies=[owner])
    def update_appointment_route(url_name: str, appointment_id: UUID, payload: AppointmentUpdate, session: Session = session_dependency, principal: Principal = authenticated) -> AppointmentOut:
        local_id = resolve_local(url_name, session, principal).id
        return appointment_out(update_appointment(
            SqlAppointmentRepository(session), SqlPatientRepository(session), SqlProcedureTypeRepository(session),
            SqlWorkerRepository(session), SqlRoomRepository(session), SqlAuditEventRepository(session),
            principal.user_id, local_id, appointment_id, payload.patient_id, payload.procedure_type_id,
            payload.worker_id, payload.room_id, payload.starts_at, payload.duration_minutes,
            SqlResourceRepository(session), SqlConsumptionRepository(session),
            None if payload.allocations is None else [item.model_dump() for item in payload.allocations],
        ))

    @app.delete("/clinic/locals/{url_name}/appointments/{appointment_id}", status_code=status.HTTP_204_NO_CONTENT, dependencies=[owner])
    def delete_appointment_route(url_name: str, appointment_id: UUID, session: Session = session_dependency, principal: Principal = authenticated) -> Response:
        local_id = resolve_local(url_name, session, principal).id
        delete_appointment(
            SqlAppointmentRepository(session), SqlAuditEventRepository(session), principal.user_id, local_id, appointment_id,
            SqlResourceRepository(session), SqlConsumptionRepository(session),
        )
        return Response(status_code=status.HTTP_204_NO_CONTENT)

    @app.get("/clinic/locals/{url_name}/appointments/{appointment_id}/consumptions", response_model=list[ConsumptionOut])
    def list_consumptions_route(url_name: str, appointment_id: UUID, session: Session = session_dependency, principal: Principal = authenticated) -> list[ConsumptionOut]:
        local_id = resolve_local(url_name, session, principal).id
        get_appointment(SqlAppointmentRepository(session), SqlAuditEventRepository(session), principal.user_id, local_id, appointment_id)
        return [consumption_out(item) for item in list_consumptions(SqlConsumptionRepository(session), appointment_id)]

    @app.post("/clinic/locals/{url_name}/appointments/{appointment_id}/consumptions/{consumption_id}/use", response_model=ConsumptionOut, dependencies=[owner])
    def use_consumption(url_name: str, appointment_id: UUID, consumption_id: UUID, payload: ConsumptionUseIn, session: Session = session_dependency, principal: Principal = authenticated) -> ConsumptionOut:
        local_id = resolve_local(url_name, session, principal).id
        return consumption_out(register_consumption(
            SqlConsumptionRepository(session), SqlResourceRepository(session), SqlAuditEventRepository(session),
            principal.user_id, local_id, appointment_id, consumption_id, payload.units,
        ))

    return app


session_factory = build_session_factory(build_engine(database_url_from_env()))
app = build_app(session_factory, allowed_origin_from_env(), PyJwtTokenService(jwt_secret_from_env()))

from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from uuid import UUID, uuid4

from care.domain.clinic_catalog import ensure_duration


class AppointmentNotFound(Exception):
    pass


class AppointmentConflict(Exception):
    pass


class InvalidAppointmentStart(ValueError):
    pass


def ensure_start(value: datetime) -> datetime:
    if value.tzinfo is None:
        raise InvalidAppointmentStart()
    return value.astimezone(timezone.utc)


@dataclass
class Appointment:
    id: UUID
    local_id: UUID
    patient_id: UUID
    procedure_type_id: UUID
    worker_id: UUID
    room_id: UUID
    starts_at: datetime
    duration_minutes: int

    @classmethod
    def register(
        cls,
        local_id: UUID,
        patient_id: UUID,
        procedure_type_id: UUID,
        worker_id: UUID,
        room_id: UUID,
        starts_at: datetime,
        duration_minutes: int,
    ) -> "Appointment":
        return cls(
            id=uuid4(),
            local_id=local_id,
            patient_id=patient_id,
            procedure_type_id=procedure_type_id,
            worker_id=worker_id,
            room_id=room_id,
            starts_at=ensure_start(starts_at),
            duration_minutes=ensure_duration(duration_minutes),
        )

    @property
    def ends_at(self) -> datetime:
        return self.starts_at + timedelta(minutes=self.duration_minutes)

    def overlaps(self, other: "Appointment") -> bool:
        if self.room_id != other.room_id and self.worker_id != other.worker_id:
            return False
        return self.starts_at < other.ends_at and other.starts_at < self.ends_at

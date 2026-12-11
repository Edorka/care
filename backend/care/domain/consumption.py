from dataclasses import dataclass
from datetime import datetime, timezone
from enum import StrEnum
from uuid import UUID, uuid4

from care.domain.clinic_catalog import ConsumptionAlreadyUsed, InvalidUnits


class ConsumptionStatus(StrEnum):
    LOCKED = "locked"
    USED = "used"


@dataclass
class Consumption:
    id: UUID
    appointment_id: UUID
    resource_id: UUID
    units: int
    status: ConsumptionStatus
    reserved_at: datetime
    used_at: datetime | None = None

    @classmethod
    def register(cls, appointment_id: UUID, resource_id: UUID, units: int) -> "Consumption":
        if units <= 0:
            raise InvalidUnits()
        return cls(
            id=uuid4(),
            appointment_id=appointment_id,
            resource_id=resource_id,
            units=units,
            status=ConsumptionStatus.LOCKED,
            reserved_at=datetime.now(timezone.utc),
        )

    def mark_used(self, units: int) -> int:
        if self.status != ConsumptionStatus.LOCKED:
            raise ConsumptionAlreadyUsed()
        if units <= 0 or units > self.units:
            raise InvalidUnits()
        released = self.units - units
        self.units = units
        self.status = ConsumptionStatus.USED
        self.used_at = datetime.now(timezone.utc)
        return released

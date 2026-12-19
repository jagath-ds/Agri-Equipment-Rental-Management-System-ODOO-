from datetime import datetime

from pydantic import BaseModel, Field

from schemas.common import Number


class AvailabilitySlot(BaseModel):
    start_at: datetime
    end_at: datetime
    machine_id: int
    tractor_id: int | None = None
    operator_id: int


class AvailabilityResponse(BaseModel):
    slots: list[AvailabilitySlot]


class BookingCreate(BaseModel):
    farmer_id: int
    field_id: int
    machine_type_id: int
    crop: str | None = Field(default=None, max_length=50)
    start_at: datetime
    end_at: datetime
    callback_id: int | None = None


class BookingOut(BaseModel):
    id: int
    farmer_id: int
    field_id: int
    machine_type_id: int
    machine_id: int
    tractor_id: int | None = None
    operator_id: int | None = None
    crop: str | None = None
    start_at: datetime
    end_at: datetime
    rate: Number
    status: str
    job_code: str | None = None
    queue_no: int
    created_by: int
    created_at: datetime | None = None
    farmer_name: str | None = None
    operator_name: str | None = None
    machine_code: str | None = None
    field_name: str | None = None
    village_name: str | None = None

    model_config = {"from_attributes": True}


class BookingReschedule(BaseModel):
    start_at: datetime
    end_at: datetime


class MachineScheduleOut(BaseModel):
    machine_id: int
    code: str
    bookings: list[BookingOut]


class ScheduleBoardResponse(BaseModel):
    by_machine: list[MachineScheduleOut]
    queue: list[BookingOut]

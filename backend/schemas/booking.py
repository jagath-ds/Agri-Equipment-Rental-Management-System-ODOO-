from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field

from schemas.common import Number


class AvailabilitySlot(BaseModel):
    start_at: datetime
    end_at: datetime
    machine_id: int
    tractor_id: int | None = None
    operator_id: int
    machine_code: str
    tractor_code: str | None
    operator_name: str
    operator_name_hi: str | None


class FreeWindow(BaseModel):
    start_at: datetime
    end_at: datetime


class AvailabilityResponse(BaseModel):
    slots: list[AvailabilitySlot]
    free: list[FreeWindow]


class TimeCheck(BaseModel):
    available: bool
    machine_code: str | None = None
    tractor_code: str | None = None
    operator_name: str | None = None
    operator_name_hi: str | None = None
    next_free_slot: FreeWindow | None = None


class BookingCreate(BaseModel):
    farmer_id: int | None = None
    field_id: int
    machine_type_id: int
    crop: str | None = Field(default=None, max_length=50)
    start_at: datetime
    end_at: datetime
    callback_id: int | None = None
    preferred_lang: Literal["hi", "en"] | None = None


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
    farmer_name_hi: str | None = None
    operator_name: str | None = None
    operator_name_hi: str | None = None
    machine_code: str | None = None
    tractor_code: str | None = None
    machine_type_name: str | None = None
    unit: str | None = None
    field_name: str | None = None
    acres: Number | None = None
    village_name: str | None = None
    delay_flag: str | None = None
    needs_move: bool = False
    has_photo: bool = False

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

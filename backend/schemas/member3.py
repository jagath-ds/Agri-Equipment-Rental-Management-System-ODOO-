"""Member 3 v4 request schemas. Values are validated before service calls."""

from datetime import datetime
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, StringConstraints
from typing_extensions import Annotated


FourDigitCode = Annotated[str, StringConstraints(pattern=r"^[0-9]{4}$", strict=True)]


class JobStart(BaseModel):
    meter_reading: Decimal = Field(ge=0)
    started_at: datetime | None = None


class JobPause(BaseModel):
    meter_reading: Decimal = Field(ge=0)
    reason: Literal["stuck", "breakdown"]
    paused_at: datetime | None = None


class JobEnd(BaseModel):
    meter_reading: Decimal = Field(ge=0)
    actual_acres: Decimal = Field(ge=0)
    photo_reference: str | None = Field(default=None, min_length=1, max_length=255)
    confirmation_code: FourDigitCode
    ended_at: datetime | None = None


class DieselCreate(BaseModel):
    machine_id: int = Field(gt=0)
    booking_id: int | None = Field(default=None, gt=0)
    litres: Decimal = Field(gt=0)
    cost: Decimal = Field(ge=0)
    recorded_at: datetime | None = None


class PaymentCreate(BaseModel):
    bill_id: int = Field(gt=0)
    amount: Decimal = Field(gt=0)
    mode: Literal["cash", "upi"]


class BillReminder(BaseModel):
    bill_id: int = Field(gt=0)


class BreakdownCreate(BaseModel):
    machine_id: int = Field(gt=0)
    booking_id: int | None = Field(default=None, gt=0)
    issue: str = Field(min_length=1, max_length=2000)
    reported_at: datetime | None = None


class RepairCreate(BaseModel):
    machine_id: int = Field(gt=0)
    type: Literal["breakdown", "service"]
    issue: str = Field(min_length=1, max_length=2000)
    cost: Decimal = Field(default=Decimal("0"), ge=0)
    booking_id: int | None = Field(default=None, gt=0)
    reported_at: datetime | None = None


class RepairComplete(BaseModel):
    machine_id: int | None = Field(default=None, gt=0)
    completion_details: str = Field(default="Completed via repair desk", min_length=1, max_length=2000)
    cost: Decimal | None = Field(default=None, ge=0)
    completed_at: datetime | None = None


class ServiceStart(BaseModel):
    started_at: datetime | None = None
    issue: str = Field(default="Scheduled machine servicing", min_length=1, max_length=2000)
    cost: Decimal = Field(default=Decimal("0"), ge=0)


class ServiceComplete(BaseModel):
    details: str = Field(min_length=1, max_length=2000)
    cost: Decimal | None = Field(default=None, ge=0)
    completed_at: datetime | None = None


class MarkServiced(BaseModel):
    """Compatibility payload that completes a specific open service record."""
    mark_serviced: Literal[True]
    service_id: int = Field(gt=0)
    completion_details: str = Field(default="Scheduled service completed", min_length=1, max_length=2000)
    cost: Decimal | None = Field(default=None, ge=0)
    completed_at: datetime | None = None


class ToolCheckout(BaseModel):
    machine_id: int = Field(gt=0)
    farmer_id: int = Field(gt=0)
    days_booked: int = Field(gt=0)
    condition_out: str = Field(min_length=1, max_length=2000)


class ToolCheckin(BaseModel):
    condition_in: str = Field(min_length=1, max_length=2000)
    damage_fee: Decimal = Field(default=Decimal("0"), ge=0)
    assessed_late_days: Decimal | None = Field(default=None, ge=0)
    cleared_for_rental: bool = True


class Member3Out(BaseModel):
    model_config = ConfigDict(from_attributes=True)

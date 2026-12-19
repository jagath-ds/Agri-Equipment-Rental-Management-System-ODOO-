from datetime import datetime
from decimal import Decimal
from typing import Annotated, Literal

from pydantic import BaseModel, Field

from schemas.common import Name, NewPassword, Number, Phone

Wage = Annotated[Decimal, Field(ge=0, max_digits=10, decimal_places=2)]
Percent = Annotated[Decimal, Field(ge=0, le=100, decimal_places=2)]


class UserCreate(BaseModel):
    name: Name
    phone: Phone
    password: NewPassword
    role: str
    name_hi: Name | None = None
    preferred_lang: Literal["hi", "en"] = None
    village: str | None = None
    village_id: int | None = None
    hourly_wage: Wage | None = None
    group_discount_pct: Percent = None


class UserUpdate(BaseModel):
    name: Name = None
    phone: Phone = None
    role: str = None
    name_hi: Name | None = None
    preferred_lang: Literal["hi", "en"] = None
    village: str | None = None
    village_id: int | None = None
    hourly_wage: Wage | None = None
    group_discount_pct: Percent = None
    on_leave: bool = None
    is_active: bool = None


class LeaveUpdate(BaseModel):
    on_leave: bool


class OperatorOut(BaseModel):
    id: int
    name: str
    name_hi: str | None
    village: str | None
    on_leave: bool


class LeaveResult(OperatorOut):
    moved_jobs: int = 0
    jobs_left: int = 0
    left_booking_ids: list[int] = []


class PasswordReset(BaseModel):
    password: NewPassword


class UserOut(BaseModel):
    id: int
    name: str
    name_hi: str | None
    phone: str
    role: str
    village_id: int | None
    village: str | None
    preferred_lang: str
    hourly_wage: Number | None
    group_discount_pct: Number
    on_leave: bool
    is_active: bool
    created_at: datetime

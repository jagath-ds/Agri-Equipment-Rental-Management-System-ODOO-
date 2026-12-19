from datetime import datetime
from typing import Literal

from pydantic import BaseModel

from schemas.common import Phone


class CallbackCreate(BaseModel):
    phone: Phone
    note: str | None = None


class CallbackUpdate(BaseModel):
    action: Literal["no_booking", "not_reachable"]


class CallbackOut(BaseModel):
    id: int
    phone: str
    farmer_id: int | None = None
    farmer_name: str | None = None
    farmer_name_hi: str | None = None
    note: str | None = None
    tries: int
    status: str
    booking_id: int | None = None
    created_by: int | None = None
    created_at: datetime | None = None

    model_config = {"from_attributes": True}

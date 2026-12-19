from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field


class CallbackCreate(BaseModel):
    phone: str = Field(min_length=6, max_length=15)
    note: str | None = None


class CallbackUpdate(BaseModel):
    action: Literal["no_booking", "not_reachable"]


class CallbackOut(BaseModel):
    id: int
    phone: str
    farmer_id: int | None = None
    note: str | None = None
    tries: int
    status: str
    booking_id: int | None = None
    created_by: int | None = None
    created_at: datetime | None = None

    model_config = {"from_attributes": True}
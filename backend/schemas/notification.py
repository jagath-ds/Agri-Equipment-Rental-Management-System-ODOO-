from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel, Field


class NotificationRespond(BaseModel):
    response: Literal["keep", "reschedule", "cancel"]


class NotificationOut(BaseModel):
    id: int
    user_id: int
    booking_id: int | None = None
    type: str
    text_hi: str
    text_en: str
    response: str | None = None
    is_read: bool
    created_at: datetime | None = None

    model_config = {"from_attributes": True}


class RainAlertRequest(BaseModel):
    village_ids: list[int] = Field(min_length=1)
    date: date


class RainAlertResponse(BaseModel):
    notified_count: int


class RainAlertStatusItem(BaseModel):
    notification_id: int
    booking_id: int | None = None
    farmer_id: int
    farmer_name: str
    phone: str
    village_id: int
    response: str | None = None


class RainAlertStatusResponse(BaseModel):
    replied: list[RainAlertStatusItem]
    pending: list[RainAlertStatusItem]
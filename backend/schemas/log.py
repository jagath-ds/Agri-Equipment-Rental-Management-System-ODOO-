from datetime import datetime
from typing import Any

from pydantic import BaseModel


class AuditLogOut(BaseModel):
    id: int
    user_id: int
    user_name: str
    module: str
    record_id: int
    action: str
    details: Any
    created_at: datetime


class SmsMessageOut(BaseModel):
    id: int
    direction: str
    phone: str
    user_name: str | None
    text: str
    status: str
    error: str | None
    created_at: datetime


class SystemStatus(BaseModel):
    db_connected: bool
    users_count: int
    users_by_role: dict[str, int]
    bookings_today: int
    machines_in_repair: int
    failed_sms_count: int
    open_callbacks: int
    recent_errors: list[SmsMessageOut]

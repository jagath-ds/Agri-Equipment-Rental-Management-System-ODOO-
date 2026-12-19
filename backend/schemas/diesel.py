from datetime import datetime

from pydantic import BaseModel

from schemas.common import NotNegative, Positive


class DieselCreate(BaseModel):
    machine_id: int
    booking_id: int | None = None
    litres: Positive
    cost: NotNegative
    recorded_at: datetime | None = None

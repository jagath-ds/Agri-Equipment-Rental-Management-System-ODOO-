from datetime import datetime
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, Field

from schemas.common import NotNegative


class RepairCreate(BaseModel):
    machine_id: int
    type: Literal["breakdown", "service"]
    issue: str = Field(min_length=1, max_length=2000)
    cost: NotNegative = Decimal("0")
    booking_id: int | None = None
    reported_at: datetime | None = None


class RepairComplete(BaseModel):
    machine_id: int | None = None
    completion_details: str = Field(default="Completed", min_length=1, max_length=2000)
    cost: NotNegative | None = None
    completed_at: datetime | None = None

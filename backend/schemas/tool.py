from decimal import Decimal

from pydantic import BaseModel, Field

from schemas.common import NotNegative


class ToolCheckout(BaseModel):
    machine_id: int
    farmer_id: int
    days_booked: int = Field(gt=0, le=365)
    condition_out: str = Field(min_length=1, max_length=2000)


class ToolCheckin(BaseModel):
    condition_in: str = Field(min_length=1, max_length=2000)
    damage_fee: NotNegative = Decimal("0")
    assessed_late_days: NotNegative | None = None
    late_days_reason: str | None = Field(default=None, max_length=500)
    cleared_for_rental: bool = True

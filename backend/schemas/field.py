from datetime import datetime
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, Field

from schemas.common import Name, Number


class FieldUpdate(BaseModel):
    village_id: int
    name: Name
    size: Decimal = Field(gt=0, lt=100000)
    unit: Literal["bigha", "acre"] = "acre"


class FieldCreate(FieldUpdate):
    farmer_id: int | None = None


class FieldOut(BaseModel):
    id: int
    farmer_id: int
    farmer_name: str
    farmer_name_hi: str | None
    village_id: int
    village_name: str
    name: str
    acres: Number
    created_at: datetime

from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, Field

from schemas.common import Number


class FieldCreate(BaseModel):
    farmer_id: int
    village_id: int
    name: str = Field(min_length=1, max_length=100)
    size: Decimal = Field(gt=0)
    unit: Literal["bigha", "acre"] = "acre"


class FieldOut(BaseModel):
    id: int
    farmer_id: int
    village_id: int
    name: str
    acres: Number

    model_config = {"from_attributes": True}

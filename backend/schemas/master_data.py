from decimal import Decimal
from typing import Annotated, Literal

from pydantic import BaseModel, Field, StringConstraints

from schemas.common import Name, Number

Rate = Annotated[Decimal, Field(gt=0, max_digits=10, decimal_places=2)]
Hours = Annotated[Decimal, Field(ge=0, max_digits=10, decimal_places=2)]
Interval = Annotated[Decimal, Field(gt=0, max_digits=10, decimal_places=2)]
BighaToAcre = Annotated[Decimal, Field(gt=0, max_digits=6, decimal_places=4)]
ShortName = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=50)]
Code = Annotated[
    str, StringConstraints(strip_whitespace=True, to_upper=True, min_length=1, max_length=20)
]
Unit = Literal["hour", "acre", "day"]
MachineStatus = Literal["available", "busy", "in_repair"]


class VillageCreate(BaseModel):
    name: Name
    district: ShortName
    bigha_to_acre: BighaToAcre


class VillageUpdate(BaseModel):
    name: Name = None
    district: ShortName = None
    bigha_to_acre: BighaToAcre = None


class VillageOut(BaseModel):
    id: int
    name: str
    district: str
    bigha_to_acre: Number


class MachineTypeCreate(BaseModel):
    name: ShortName
    unit: Unit
    rate: Rate
    needs_tractor: bool = False
    service_interval_hours: Interval | None = None
    is_small_tool: bool = False


class MachineTypeUpdate(BaseModel):
    name: ShortName = None
    unit: Unit = None
    rate: Rate = None
    needs_tractor: bool = None
    service_interval_hours: Interval | None = None
    is_small_tool: bool = None


class MachineTypeOut(BaseModel):
    id: int
    name: str
    unit: str
    rate: Number
    needs_tractor: bool
    service_interval_hours: Number | None
    is_small_tool: bool


class MachineCreate(BaseModel):
    type_id: int
    code: Code
    engine_hours: Hours = Decimal("0")
    service_due_at_hours: Hours | None = None


class MachineUpdate(BaseModel):
    status: MachineStatus = None
    mark_serviced: bool = False
    type_id: int = None
    code: Code = None
    engine_hours: Hours = None
    service_due_at_hours: Hours | None = None


class MachineOut(BaseModel):
    id: int
    code: str
    type_id: int
    type_name: str
    status: str
    engine_hours: Number
    service_due_at_hours: Number | None
    service_warning: bool
    is_tool: bool

from typing import Annotated, Literal

from pydantic import BaseModel, Field, StringConstraints

from schemas.common import NotNegative

JobCode = Annotated[str, StringConstraints(pattern=r"^[0-9]{4}$")]


class JobStart(BaseModel):
    meter_reading: NotNegative


class JobPause(BaseModel):
    reason: Literal["stuck", "breakdown"]
    meter_reading: NotNegative | None = None
    machine_id: int | None = None
    issue: str | None = Field(default=None, max_length=2000)


class JobResume(BaseModel):
    meter_reading: NotNegative | None = None


class JobEnd(BaseModel):
    meter_reading: NotNegative
    actual_acres: NotNegative
    confirmation_code: JobCode
    photo_reference: str | None = Field(default=None, min_length=1, max_length=255)

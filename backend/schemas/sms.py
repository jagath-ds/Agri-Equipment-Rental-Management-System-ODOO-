from typing import Annotated

from pydantic import BaseModel, StringConstraints


class SmsContent(BaseModel):
    sender: str
    message: str


class IncomingSms(BaseModel):
    id: Annotated[str, StringConstraints(min_length=1, max_length=100)]
    event: str
    payload: SmsContent

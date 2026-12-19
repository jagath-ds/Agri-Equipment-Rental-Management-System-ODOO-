from typing import Annotated

from fastapi import APIRouter, Depends, Header, HTTPException, Request

from core.security import is_signed_by_gateway
from schemas.sms import IncomingSms
from services import sms as sms_service

router = APIRouter(prefix="/api/sms", tags=["sms"])


async def check_signature(
    request: Request,
    x_timestamp: Annotated[str, Header()] = "",
    x_signature: Annotated[str, Header()] = "",
):
    if not is_signed_by_gateway(await request.body(), x_timestamp, x_signature):
        raise HTTPException(401, "Wrong signature.")


@router.post("/incoming", dependencies=[Depends(check_signature)])
def incoming(data: IncomingSms):
    if data.event == "sms:received":
        sms_service.receive_sms(data.id, data.payload.sender, data.payload.message)
    return {"ok": True}

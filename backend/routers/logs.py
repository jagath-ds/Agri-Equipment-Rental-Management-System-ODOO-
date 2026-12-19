from datetime import date
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, Query

from core.rbac import allow_all
from database import get_db
from schemas.log import AuditLogOut, SmsMessageOut
from services import logs as logs_service

router = APIRouter(prefix="/api", tags=["logs"])

Page = Annotated[int, Query(ge=1, le=100000)]
PageSize = Annotated[int, Query(ge=1, le=500)]


@router.get("/audit-logs", response_model=list[AuditLogOut])
def list_audit_logs(
    user_id: int | None = None,
    module: str | None = None,
    from_date: date | None = None,
    to_date: date | None = None,
    page: Page = 1,
    page_size: PageSize = 100,
    conn=Depends(get_db),
    access=Depends(allow_all("logs", "read")),
):
    return logs_service.list_audit_logs(
        conn, user_id, module, from_date, to_date, page, page_size
    )


@router.get("/sms-messages", response_model=list[SmsMessageOut])
def list_sms_messages(
    direction: Literal["in", "out"] | None = None,
    status: Literal["sent", "failed", "received"] | None = None,
    phone: str | None = None,
    page: Page = 1,
    page_size: PageSize = 100,
    conn=Depends(get_db),
    access=Depends(allow_all("logs", "read")),
):
    return logs_service.list_sms_messages(conn, direction, status, phone, page, page_size)

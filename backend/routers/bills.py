from fastapi import APIRouter, BackgroundTasks, Depends

from core.rbac import allow, allow_all, own_id
from database import get_db
from schemas.payment import BillReminder
from services import bills as bills_service
from services.sms import send_all

router = APIRouter(prefix="/api/bills", tags=["bills"])


@router.get("")
def list_bills(conn=Depends(get_db), access=Depends(allow("bills", "read"))):
    return bills_service.list_bills(conn, own_id("bills", access))


@router.get("/{bill_id}")
def get_bill(bill_id: int, conn=Depends(get_db), access=Depends(allow("bills", "read"))):
    return bills_service.get_bill(conn, bill_id, own_id("bills", access))


@router.post("/remind")
def remind(
    background: BackgroundTasks,
    data: BillReminder | None = None,
    conn=Depends(get_db),
    access=Depends(allow_all("bills", "update")),
):
    if data is None or data.bill_id is None:
        messages = bills_service.remind_everyone(conn, access.user)
    else:
        messages = bills_service.send_bill_reminder(conn, access.user, data.bill_id)
    background.add_task(send_all, messages)
    return {"ok": True, "count": len(messages)}

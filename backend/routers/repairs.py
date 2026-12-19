from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException

from core.rbac import allow, own_id
from database import get_db
from schemas.repair import RepairComplete, RepairCreate
from services import repairs as repairs_service
from services.sms import send_all

router = APIRouter(prefix="/api/repairs", tags=["repairs"])


@router.get("")
def list_repairs(conn=Depends(get_db), access=Depends(allow("repairs", "read"))):
    return repairs_service.list_repairs(conn, own_id("repairs", access))


@router.post("", status_code=201)
def create_repair(
    data: RepairCreate,
    background: BackgroundTasks,
    conn=Depends(get_db),
    access=Depends(allow("repairs", "create")),
):
    operator_id = own_id("repairs", access)
    if data.type == "service":
        if operator_id is not None:
            raise HTTPException(403, "Only the office can start a service.")
        return repairs_service.start_machine_service(conn, access.user, data)

    repair, messages = repairs_service.report_machine_breakdown(
        conn, access.user, operator_id, data
    )
    background.add_task(send_all, messages)
    return repair


@router.post("/{repair_id}/done")
def complete_repair(
    repair_id: int,
    data: RepairComplete,
    conn=Depends(get_db),
    access=Depends(allow("repairs", "update")),
):
    reporter_id = own_id("repairs", access)
    return repairs_service.complete_machine_repair(
        conn, access.user, reporter_id, repair_id, data
    )

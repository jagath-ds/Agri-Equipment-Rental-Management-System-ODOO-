from fastapi import APIRouter, Depends

from core.rbac import allow, own_id
from database import get_db
from schemas.diesel import DieselCreate
from services import diesel as diesel_service

router = APIRouter(prefix="/api/diesel", tags=["diesel"])


@router.get("")
def list_diesel(conn=Depends(get_db), access=Depends(allow("diesel", "read"))):
    return diesel_service.list_diesel_entries(conn, own_id("diesel", access))


@router.post("", status_code=201)
def create_diesel(
    data: DieselCreate, conn=Depends(get_db), access=Depends(allow("diesel", "create"))
):
    operator_id = own_id("diesel", access)
    return diesel_service.create_diesel_entry(conn, access.user, operator_id, data)

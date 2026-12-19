from fastapi import APIRouter, Depends, HTTPException

from core.rbac import allow, allow_all, own_id
from database import get_db
from schemas.tool import ToolCheckin, ToolCheckout
from services import tools as tools_service

router = APIRouter(prefix="/api/tools", tags=["tools"])


@router.get("")
def list_tools(conn=Depends(get_db), access=Depends(allow_all("tools", "read"))):
    return tools_service.list_tools_counter(conn)


@router.post("/checkout", status_code=201)
def checkout_tool(
    data: ToolCheckout, conn=Depends(get_db), access=Depends(allow("tools", "create"))
):
    if own_id("tools", access) not in (None, data.farmer_id):
        raise HTTPException(403, "Farmers may only take tools for themselves.")
    return tools_service.checkout_small_tool(conn, access.user, data)


@router.post("/rentals/{rental_id}/checkin")
def check_in_tool(
    rental_id: int,
    data: ToolCheckin,
    conn=Depends(get_db),
    access=Depends(allow_all("tools", "update")),
):
    return tools_service.check_in_small_tool(conn, access.user, rental_id, data)

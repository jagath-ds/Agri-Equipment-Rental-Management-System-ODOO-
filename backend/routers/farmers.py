from fastapi import APIRouter, Depends

from core.rbac import allow_all
from database import get_db
from schemas.farmer import FarmerCreate, FarmerOut, NewFarmerOut
from services import farmers as farmers_service

router = APIRouter(prefix="/api/farmers", tags=["farmers"])


@router.get("", response_model=list[FarmerOut])
def list_farmers(
    search: str | None = None,
    conn=Depends(get_db),
    access=Depends(allow_all("farmers", "read")),
):
    return farmers_service.list_farmers(conn, search)


@router.post("", response_model=NewFarmerOut, status_code=201)
def create_farmer(
    data: FarmerCreate, conn=Depends(get_db), access=Depends(allow_all("farmers", "create"))
):
    return farmers_service.create_farmer(conn, access.user, data)

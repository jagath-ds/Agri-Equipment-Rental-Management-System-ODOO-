from fastapi import APIRouter, Depends

from core.rbac import allow, allow_all, own_id
from database import get_db
from schemas.payment import PaymentCreate
from services import payments as payments_service

router = APIRouter(prefix="/api/payments", tags=["payments"])


@router.get("")
def list_payments(conn=Depends(get_db), access=Depends(allow("payments", "read"))):
    return payments_service.list_payments(conn, own_id("payments", access))


@router.post("", status_code=201)
def create_payment(
    data: PaymentCreate, conn=Depends(get_db), access=Depends(allow_all("payments", "create"))
):
    return payments_service.record_payment(conn, access.user, data)

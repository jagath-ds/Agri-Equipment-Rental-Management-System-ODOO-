from fastapi import APIRouter, Depends

from core.rbac import allow_all
from database import get_db
from schemas.finance import FinanceCreate, FinanceOut, FinanceUpdate
from services import crud
from services import finances as finances_service

router = APIRouter(prefix="/api/finances", tags=["finances"])


@router.get("", response_model=list[FinanceOut])
def list_finances(conn=Depends(get_db), access=Depends(allow_all("finances", "read"))):
    return finances_service.list_finances(conn)


@router.post("", response_model=FinanceOut, status_code=201)
def create_finance(
    data: FinanceCreate, conn=Depends(get_db), access=Depends(allow_all("finances", "create"))
):
    return finances_service.create_finance(conn, access.user, data.model_dump())


@router.patch("/{finance_id}", response_model=FinanceOut)
def update_finance(
    finance_id: int,
    data: FinanceUpdate,
    conn=Depends(get_db),
    access=Depends(allow_all("finances", "update")),
):
    values = data.model_dump(exclude_unset=True)
    return finances_service.update_finance(conn, access.user, finance_id, values)


@router.delete("/{finance_id}", status_code=204)
def delete_finance(
    finance_id: int, conn=Depends(get_db), access=Depends(allow_all("finances", "delete"))
):
    crud.delete(conn, access.user, "finances", finance_id)

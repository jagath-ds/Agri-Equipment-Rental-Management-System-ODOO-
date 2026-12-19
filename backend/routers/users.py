from fastapi import APIRouter, Depends

from core.deps import get_current_user
from core.rbac import allow_all
from database import get_db
from schemas.user import LeaveResult, LeaveUpdate, OperatorOut, PasswordReset, UserCreate, UserOut, UserUpdate
from services import users as users_service

router = APIRouter(prefix="/api/users", tags=["users"])


@router.get("", response_model=list[UserOut])
def list_users(
    search: str | None = None,
    role: str | None = None,
    conn=Depends(get_db),
    access=Depends(allow_all("users", "read")),
):
    return users_service.list_users(conn, search, role)


@router.get("/operators", response_model=list[OperatorOut])
def list_operators(conn=Depends(get_db), access=Depends(allow_all("machines", "read"))):
    return users_service.list_operators(conn)


@router.patch("/{user_id}/leave", response_model=LeaveResult)
def set_leave(
    user_id: int,
    data: LeaveUpdate,
    conn=Depends(get_db),
    access=Depends(allow_all("machines", "update")),
):
    return users_service.set_leave(conn, access.user, user_id, data.on_leave)


@router.post("", response_model=UserOut, status_code=201)
def create_user(data: UserCreate, conn=Depends(get_db), user=Depends(get_current_user)):
    return users_service.create_user(conn, user, data)


@router.patch("/{user_id}", response_model=UserOut)
def update_user(
    user_id: int,
    data: UserUpdate,
    conn=Depends(get_db),
    access=Depends(allow_all("users", "update")),
):
    return users_service.update_user(conn, access.user, user_id, data)


@router.post("/{user_id}/reset-password", status_code=204)
def reset_password(
    user_id: int,
    data: PasswordReset,
    conn=Depends(get_db),
    access=Depends(allow_all("users", "update")),
):
    users_service.reset_password(conn, access.user, user_id, data.password)

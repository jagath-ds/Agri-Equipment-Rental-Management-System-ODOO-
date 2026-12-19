from fastapi import APIRouter, Depends

from core.rbac import allow_all
from database import get_db
from schemas.permission import PermissionsGrid, PermissionsUpdate, RolePermissions
from services import permissions as permissions_service

router = APIRouter(prefix="/api/permissions", tags=["permissions"])


@router.get("", response_model=PermissionsGrid)
def get_grid(conn=Depends(get_db), access=Depends(allow_all("permissions", "read"))):
    return permissions_service.get_grid(conn)


@router.put("/{role_name}", response_model=RolePermissions)
def save_role(
    role_name: str,
    data: PermissionsUpdate,
    conn=Depends(get_db),
    access=Depends(allow_all("permissions", "update")),
):
    rows = [row.model_dump() for row in data.permissions]
    return permissions_service.save_role(conn, access.user, role_name, rows)

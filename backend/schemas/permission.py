from typing import Literal

from pydantic import BaseModel

from schemas.auth import PermissionOut


class PermissionIn(BaseModel):
    module: str
    can_create: bool
    can_read: bool
    can_update: bool
    can_delete: bool
    scope: Literal["all", "own"]


class PermissionsUpdate(BaseModel):
    permissions: list[PermissionIn]


class PermissionsGrid(BaseModel):
    modules: list[str]
    roles: dict[str, list[PermissionOut]]


class RolePermissions(BaseModel):
    role: str
    permissions: list[PermissionOut]

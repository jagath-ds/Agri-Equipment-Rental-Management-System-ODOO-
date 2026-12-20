from typing import Literal

from pydantic import BaseModel

from schemas.common import Name, NewPassword, Phone


class LoginRequest(BaseModel):
    phone: str
    password: str


class RegisterRequest(BaseModel):
    name: Name
    name_hi: Name | None = None
    phone: Phone
    password: NewPassword
    village_id: int
    preferred_lang: Literal["hi", "en"] = "hi"


class PublicVillageOut(BaseModel):
    id: int
    name: str
    district: str


class RoleOut(BaseModel):
    id: int
    name: str


class LoginUser(BaseModel):
    id: int
    name: str
    phone: str


class LoginResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: LoginUser
    role: RoleOut


class MeUser(LoginUser):
    name_hi: str | None
    preferred_lang: str
    village: str | None
    is_active: bool


class PermissionOut(BaseModel):
    module: str
    can_create: bool
    can_read: bool
    can_update: bool
    can_delete: bool
    scope: str


class MeResponse(BaseModel):
    user: MeUser
    role: RoleOut
    permissions: list[PermissionOut]

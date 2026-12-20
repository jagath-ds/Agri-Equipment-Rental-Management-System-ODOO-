from fastapi import APIRouter, Depends, HTTPException

from core.deps import get_current_user
from database import get_db
from schemas.auth import (
    LoginRequest,
    LoginResponse,
    MeResponse,
    PublicVillageOut,
    RegisterRequest,
)
from services import auth as auth_service

router = APIRouter(prefix="/api", tags=["auth"])


@router.get("/auth/villages", response_model=list[PublicVillageOut])
def public_villages(conn=Depends(get_db)):
    return auth_service.list_public_villages(conn)


@router.post("/auth/login", response_model=LoginResponse)
def login(data: LoginRequest, conn=Depends(get_db)):
    result = auth_service.login(conn, data.phone, data.password)
    if result is None:
        raise HTTPException(401, "Wrong phone number or password.")
    return result


@router.post("/auth/register", response_model=LoginResponse, status_code=201)
def register(data: RegisterRequest, conn=Depends(get_db)):
    return auth_service.register_farmer(conn, data)


@router.get("/me", response_model=MeResponse)
def me(user=Depends(get_current_user), conn=Depends(get_db)):
    return auth_service.describe_me(conn, user)

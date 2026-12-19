from fastapi import APIRouter, Depends

from core.rbac import allow_all
from database import get_db
from schemas.log import SystemStatus
from services import system as system_service

router = APIRouter(prefix="/api/system", tags=["system"])


@router.get("/status", response_model=SystemStatus)
def get_status(conn=Depends(get_db), access=Depends(allow_all("logs", "read"))):
    return system_service.get_status(conn)

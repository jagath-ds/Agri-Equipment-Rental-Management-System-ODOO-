from dataclasses import dataclass

from fastapi import Depends, Header, HTTPException
from sqlalchemy.orm import Session

from database import get_db
from models import AuditLog, User


@dataclass
class AccessContext:
    user: User
    scope: str = "all"  # "all" | "own"


def allow(module: str, action: str):
    def _checker(
        x_user_id: int | None = Header(default=None, alias="X-User-Id"),
        db: Session = Depends(get_db),
    ) -> AccessContext:
        user_id = x_user_id or 1
        user = db.query(User).filter(User.id == user_id, User.is_active == True).first()  # noqa: E712
        if not user:
            raise HTTPException(status_code=401, detail="User not found (stub auth)")
        scope = "own" if user.role and user.role.name in ("farmer", "operator") else "all"
        return AccessContext(user=user, scope=scope)

    return _checker


def log_audit(
    db: Session,
    user_id: int,
    module: str,
    record_id: int,
    action: str,
    details: dict | None = None,
) -> None:
    db.add(
        AuditLog(
            user_id=user_id,
            module=module,
            record_id=record_id,
            action=action,
            details=details,
        )
    )
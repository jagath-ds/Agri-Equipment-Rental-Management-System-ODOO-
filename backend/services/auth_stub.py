from dataclasses import dataclass

import psycopg
from fastapi import Depends, Header, HTTPException
from psycopg.rows import dict_row
from psycopg.types.json import Jsonb

from config import settings


def get_conn():
    """Temporary psycopg connection helper until Member 1 pushes raw-SQL database.py."""
    with psycopg.connect(
        settings.database_url.replace("postgresql+psycopg://", "postgresql://"),
        row_factory=dict_row,
        options="-c timezone=UTC",
    ) as conn:
        yield conn


@dataclass
class AccessContext:
    user: dict
    scope: str = "all"  # "all" | "own"


def allow(module: str, action: str):
    def _checker(
        x_user_id: int | None = Header(default=None, alias="X-User-Id"),
        conn: psycopg.Connection = Depends(get_conn),
    ) -> AccessContext:
        user_id = x_user_id or 1
        sql = """
            SELECT u.id, u.name, u.phone, u.is_active, r.name AS role_name
            FROM users u
            JOIN roles r ON u.role_id = r.id
            WHERE u.id = %s AND u.is_active = TRUE
        """
        with conn.cursor() as cur:
            cur.execute(sql, (user_id,))
            user = cur.fetchone()

        if not user:
            raise HTTPException(status_code=401, detail="User not found (stub auth)")

        scope = "own" if user["role_name"] in ("farmer", "operator") else "all"
        return AccessContext(user=user, scope=scope)

    return _checker


def log_audit(
    conn: psycopg.Connection,
    user_id: int,
    module: str,
    record_id: int,
    action: str,
    details: dict | None = None,
) -> None:
    sql = """
        INSERT INTO audit_logs (user_id, module, record_id, action, details)
        VALUES (%s, %s, %s, %s, %s)
    """
    with conn.cursor() as cur:
        cur.execute(
            sql,
            (user_id, module, record_id, action, Jsonb(details) if details is not None else None),
        )
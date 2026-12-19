"""Writes to Member 1's shared audit_logs table using bound values."""

from psycopg.types.json import Jsonb


INSERT_AUDIT_SQL = """
INSERT INTO audit_logs (user_id, module, record_id, action, details)
VALUES (%s, %s, %s, %s, %s)
RETURNING id, created_at
"""


def write_audit(conn, actor_id: int, module: str, record_id: int, action: str, details: dict):
    return conn.execute(
        INSERT_AUDIT_SQL,
        (actor_id, module, record_id, action, Jsonb(details)),
    ).fetchone()

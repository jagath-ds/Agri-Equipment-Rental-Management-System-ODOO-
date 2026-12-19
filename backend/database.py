from pathlib import Path

import psycopg
from psycopg.rows import dict_row
from psycopg_pool import ConnectionPool

from config import settings

SCHEMA_FILE = Path(__file__).parent / "schema.sql"
CONNECTION_OPTIONS = {"row_factory": dict_row, "options": "-c timezone=Asia/Kolkata"}

pool = ConnectionPool(
    settings.database_url,
    open=False,
    max_size=10,
    check=ConnectionPool.check_connection,
    kwargs=CONNECTION_OPTIONS,
)


def open_connection():
    return psycopg.connect(settings.database_url, **CONNECTION_OPTIONS)


def create_tables(conn):
    conn.execute(SCHEMA_FILE.read_text(encoding="utf-8"))


def get_db():
    with pool.connection() as conn:
        try:
            yield conn
        finally:
            conn.rollback()

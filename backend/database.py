from psycopg.rows import dict_row
from psycopg_pool import ConnectionPool

from config import settings

pool = ConnectionPool(settings.database_url,
        open=False,
        check=ConnectionPool.check_connection,
        kwargs={"row_factory": dict_row, "options": "-c timezone=Asia/Kolkata"},
)

def get_db():
    with pool.connection() as conn:
        try:
            yield conn
        finally:
            conn.rollback()

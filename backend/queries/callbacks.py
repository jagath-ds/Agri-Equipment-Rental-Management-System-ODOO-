import psycopg


def list_open_callbacks(
    conn: psycopg.Connection, condition: str, values: list
) -> list[dict]:
    sql = f"""
        SELECT id, phone, farmer_id, note, tries, status, booking_id, created_by, created_at
        FROM callbacks
        WHERE status = 'open' AND {condition}
        ORDER BY created_at ASC
    """
    with conn.cursor() as cur:
        cur.execute(sql, values)
        return cur.fetchall()


def find_farmer_id_by_phone(conn: psycopg.Connection, phone: str) -> int | None:
    sql = "SELECT id FROM users WHERE phone = %s"
    with conn.cursor() as cur:
        cur.execute(sql, (phone,))
        row = cur.fetchone()
        return row["id"] if row else None


def insert_callback(
    conn: psycopg.Connection,
    phone: str,
    farmer_id: int | None,
    note: str | None,
    created_by: int,
) -> dict:
    sql = """
        INSERT INTO callbacks (phone, farmer_id, note, tries, status, created_by)
        VALUES (%s, %s, %s, 0, 'open', %s)
        RETURNING id, phone, farmer_id, note, tries, status, booking_id, created_by, created_at
    """
    with conn.cursor() as cur:
        cur.execute(sql, (phone, farmer_id, note, created_by))
        return cur.fetchone()


def get_callback_by_id(
    conn: psycopg.Connection, callback_id: int, condition: str, values: list
) -> dict | None:
    sql = f"""
        SELECT id, phone, farmer_id, note, tries, status, booking_id, created_by, created_at
        FROM callbacks
        WHERE id = %s AND {condition}
    """
    with conn.cursor() as cur:
        cur.execute(sql, (callback_id, *values))
        return cur.fetchone()


def mark_callback_done(conn: psycopg.Connection, callback_id: int) -> dict:
    sql = """
        UPDATE callbacks
        SET status = 'done'
        WHERE id = %s
        RETURNING id, phone, farmer_id, note, tries, status, booking_id, created_by, created_at
    """
    with conn.cursor() as cur:
        cur.execute(sql, (callback_id,))
        return cur.fetchone()


def increment_callback_tries(conn: psycopg.Connection, callback_id: int) -> dict:
    sql = """
        UPDATE callbacks
        SET tries = tries + 1
        WHERE id = %s
        RETURNING id, phone, farmer_id, note, tries, status, booking_id, created_by, created_at
    """
    with conn.cursor() as cur:
        cur.execute(sql, (callback_id,))
        return cur.fetchone()

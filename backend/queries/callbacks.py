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
    sql = """
        SELECT users.id
        FROM users
        JOIN roles ON roles.id = users.role_id
        WHERE users.phone = %s AND users.is_active AND roles.name = 'farmer'
    """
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


def lock_callback(
    conn: psycopg.Connection, callback_id: int, condition: str, values: list
) -> dict | None:
    sql = f"""
        SELECT id, status
        FROM callbacks
        WHERE id = %s AND {condition}
        FOR NO KEY UPDATE
    """
    with conn.cursor() as cur:
        cur.execute(sql, (callback_id, *values))
        return cur.fetchone()


def has_open_callback(conn: psycopg.Connection, farmer_id: int, note: str) -> bool:
    sql = "SELECT 1 FROM callbacks WHERE farmer_id = %s AND note = %s AND status = 'open'"
    with conn.cursor() as cur:
        cur.execute(sql, (farmer_id, note))
        return cur.fetchone() is not None


def close_with_booking(
    conn: psycopg.Connection, callback_id: int, booking_id: int, farmer_id: int
) -> None:
    sql = """
        UPDATE callbacks
        SET status = 'done', booking_id = %s, farmer_id = COALESCE(farmer_id, %s)
        WHERE id = %s
    """
    with conn.cursor() as cur:
        cur.execute(sql, (booking_id, farmer_id, callback_id))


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

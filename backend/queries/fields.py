import psycopg


SELECT_FIELD = """
    SELECT fields.id, fields.farmer_id, users.name AS farmer_name,
           users.name_hi AS farmer_name_hi, fields.village_id, villages.name AS village_name,
           fields.name, fields.acres, fields.created_at
    FROM fields
    JOIN users ON users.id = fields.farmer_id
    JOIN villages ON villages.id = fields.village_id
"""


def list_fields(conn: psycopg.Connection, farmer_id: int | None = None) -> list[dict]:
    sql = SELECT_FIELD + """
        WHERE (%s::integer IS NULL OR fields.farmer_id = %s)
        ORDER BY fields.id DESC
    """
    with conn.cursor() as cur:
        cur.execute(sql, (farmer_id, farmer_id))
        return cur.fetchall()


def get_field(
    conn: psycopg.Connection, field_id: int, farmer_id: int | None = None
) -> dict | None:
    sql = SELECT_FIELD + """
        WHERE fields.id = %s AND (%s::integer IS NULL OR fields.farmer_id = %s)
    """
    with conn.cursor() as cur:
        cur.execute(sql, (field_id, farmer_id, farmer_id))
        return cur.fetchone()


def get_village_by_id(conn: psycopg.Connection, village_id: int) -> dict | None:
    sql = "SELECT id, bigha_to_acre FROM villages WHERE id = %s"
    with conn.cursor() as cur:
        cur.execute(sql, (village_id,))
        return cur.fetchone()


def field_active_booking_statuses(conn: psycopg.Connection, field_id: int) -> set[str]:
    sql = """
        SELECT DISTINCT status FROM bookings
        WHERE field_id = %s AND status IN ('booked', 'in_progress')
    """
    with conn.cursor() as cur:
        cur.execute(sql, (field_id,))
        return {row["status"] for row in cur.fetchall()}


def delete_field(
    conn: psycopg.Connection,
    field_id: int,
    owner_farmer_id: int | None = None,
) -> dict | None:
    if owner_farmer_id is not None:
        sql = "DELETE FROM fields WHERE id = %s AND farmer_id = %s RETURNING id, name"
        params = (field_id, owner_farmer_id)
    else:
        sql = "DELETE FROM fields WHERE id = %s RETURNING id, name"
        params = (field_id,)

    with conn.cursor() as cur:
        cur.execute(sql, params)
        return cur.fetchone()

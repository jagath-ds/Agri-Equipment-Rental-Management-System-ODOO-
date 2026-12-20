from datetime import date, datetime
from decimal import Decimal

import psycopg

SELECT_BOOKING = """
    SELECT
        bookings.id, bookings.farmer_id, bookings.field_id, bookings.machine_type_id,
        bookings.machine_id, bookings.tractor_id, bookings.operator_id, bookings.crop,
        bookings.start_at, bookings.end_at, bookings.rate, bookings.status,
        bookings.job_code, bookings.queue_no, bookings.created_by, bookings.created_at,
        u_f.name AS farmer_name,
        u_f.name_hi AS farmer_name_hi,
        u_f.phone AS farmer_phone,
        u_op.name AS operator_name,
        u_op.name_hi AS operator_name_hi,
        m.code AS machine_code,
        tractors.code AS tractor_code,
        mt.name AS machine_type_name,
        mt.unit,
        job_logs.photo_path,
        COALESCE(job_logs.photo_path ~ '^[0-9a-f]{32}\\.(jpg|png|webp)$', FALSE) AS has_photo,
        CASE WHEN bookings.status = 'booked' THEN (
            SELECT n.type FROM notifications n
            WHERE n.booking_id = bookings.id AND n.type IN ('rain', 'repair') AND n.response IS NULL
            ORDER BY n.id DESC LIMIT 1
        ) END AS delay_flag,
        bookings.status = 'booked' AND bookings.end_at > now() AND (
            m.status = 'in_repair' OR COALESCE(tractors.status = 'in_repair', FALSE)
            OR COALESCE(u_op.on_leave OR NOT u_op.is_active, TRUE)
        ) AS needs_move,
        f.name AS field_name,
        f.acres,
        f.village_id,
        v.name AS village_name
    FROM bookings
    JOIN users u_f ON bookings.farmer_id = u_f.id
    LEFT JOIN users u_op ON bookings.operator_id = u_op.id
    JOIN machines m ON bookings.machine_id = m.id
    JOIN machine_types mt ON bookings.machine_type_id = mt.id
    LEFT JOIN machines tractors ON bookings.tractor_id = tractors.id
    LEFT JOIN job_logs ON job_logs.booking_id = bookings.id
    JOIN fields f ON bookings.field_id = f.id
    JOIN villages v ON f.village_id = v.id
"""


def get_field_by_id(conn: psycopg.Connection, field_id: int) -> dict | None:
    sql = "SELECT id, farmer_id, village_id, name, acres FROM fields WHERE id = %s"
    with conn.cursor() as cur:
        cur.execute(sql, (field_id,))
        return cur.fetchone()


def get_active_farmer(conn: psycopg.Connection, farmer_id: int) -> dict | None:
    sql = """
        SELECT users.id, users.name, users.phone, users.group_discount_pct, users.preferred_lang
        FROM users
        JOIN roles ON roles.id = users.role_id
        WHERE users.id = %s AND users.is_active AND roles.name = 'farmer'
    """
    with conn.cursor() as cur:
        cur.execute(sql, (farmer_id,))
        return cur.fetchone()


def get_machine_type(conn: psycopg.Connection, machine_type_id: int) -> dict | None:
    sql = """
        SELECT id, name, unit, rate, needs_tractor, is_small_tool
        FROM machine_types
        WHERE id = %s
    """
    with conn.cursor() as cur:
        cur.execute(sql, (machine_type_id,))
        return cur.fetchone()


def get_eligible_machines(conn: psycopg.Connection, machine_type_id: int) -> list[dict]:
    sql = """
        SELECT id, type_id, code, status, engine_hours, service_due_at_hours
        FROM machines
        WHERE type_id = %s
          AND status != 'in_repair'
          AND (service_due_at_hours IS NULL OR engine_hours < service_due_at_hours)
        ORDER BY id
    """
    with conn.cursor() as cur:
        cur.execute(sql, (machine_type_id,))
        return cur.fetchall()


def get_eligible_tractors(conn: psycopg.Connection) -> list[dict]:
    sql = """
        SELECT m.id, m.type_id, m.code, m.status, m.engine_hours, m.service_due_at_hours
        FROM machines m
        JOIN machine_types mt ON m.type_id = mt.id
        WHERE mt.is_small_tool = FALSE
          AND mt.name ILIKE '%%tractor%%'
          AND m.status != 'in_repair'
          AND (m.service_due_at_hours IS NULL OR m.engine_hours < m.service_due_at_hours)
        ORDER BY m.id
    """
    with conn.cursor() as cur:
        cur.execute(sql)
        return cur.fetchall()


def get_eligible_operators(conn: psycopg.Connection) -> list[dict]:
    sql = """
        SELECT u.id, u.name, u.name_hi
        FROM users u
        JOIN roles r ON u.role_id = r.id
        WHERE r.name = 'operator'
          AND u.is_active = TRUE
          AND u.on_leave = FALSE
        ORDER BY u.id
    """
    with conn.cursor() as cur:
        cur.execute(sql)
        return cur.fetchall()


def get_machine_codes(conn: psycopg.Connection) -> dict[int, str]:
    with conn.cursor() as cur:
        cur.execute("SELECT id, code FROM machines")
        return {row["id"]: row["code"] for row in cur.fetchall()}


def get_active_bookings_in_window(
    conn: psycopg.Connection,
    win_start: datetime,
    win_end: datetime,
    exclude_booking_id: int | None = None,
) -> list[dict]:
    sql = """
        SELECT b.id, b.machine_id, b.tractor_id, b.operator_id, b.start_at, b.end_at, f.village_id
        FROM bookings b
        JOIN fields f ON b.field_id = f.id
        WHERE b.status IN ('booked', 'in_progress')
          AND b.start_at < %s
          AND b.end_at > %s
    """
    params: list = [win_end, win_start]
    if exclude_booking_id is not None:
        sql += " AND b.id != %s"
        params.append(exclude_booking_id)

    with conn.cursor() as cur:
        cur.execute(sql, tuple(params))
        return cur.fetchall()


def lock_day(conn: psycopg.Connection, day: date) -> None:
    with conn.cursor() as cur:
        cur.execute("SELECT pg_advisory_xact_lock(%s)", (day.toordinal(),))


def try_lock_day(conn: psycopg.Connection, day: date) -> bool:
    with conn.cursor() as cur:
        cur.execute("SELECT pg_try_advisory_xact_lock(%s) AS locked", (day.toordinal(),))
        return bool(cur.fetchone()["locked"])


def lock_booking(conn: psycopg.Connection, booking_id: int) -> None:
    with conn.cursor() as cur:
        cur.execute("SELECT id FROM bookings WHERE id = %s FOR NO KEY UPDATE", (booking_id,))


def lock_operator_bookings(conn: psycopg.Connection, operator_id: int) -> list[dict]:
    sql = """
        SELECT bookings.id, bookings.status, bookings.start_at, bookings.end_at, fields.village_id
        FROM bookings
        JOIN fields ON fields.id = bookings.field_id
        WHERE bookings.operator_id = %s
          AND (bookings.status = 'in_progress'
               OR (bookings.status = 'booked' AND bookings.end_at > now()))
        ORDER BY bookings.id
        FOR NO KEY UPDATE OF bookings
    """
    with conn.cursor() as cur:
        cur.execute(sql, (operator_id,))
        return cur.fetchall()


def set_operator(conn: psycopg.Connection, booking_id: int, operator_id: int) -> dict:
    with conn.cursor() as cur:
        cur.execute("UPDATE bookings SET operator_id = %s WHERE id = %s", (operator_id, booking_id))
    return get_booking_detail(conn, booking_id)


def lock_machines_for_update(conn: psycopg.Connection, machine_ids: list[int]) -> list[dict]:
    sql = """
        SELECT id, status, engine_hours, service_due_at_hours
        FROM machines
        WHERE id = ANY(%s)
        ORDER BY id
        FOR NO KEY UPDATE
    """
    with conn.cursor() as cur:
        cur.execute(sql, (sorted(machine_ids),))
        return cur.fetchall()


def lock_operator_for_update(conn: psycopg.Connection, operator_id: int) -> dict | None:
    sql = """
        SELECT id
        FROM users
        WHERE id = %s AND is_active = TRUE AND on_leave = FALSE
        FOR NO KEY UPDATE
    """
    with conn.cursor() as cur:
        cur.execute(sql, (operator_id,))
        return cur.fetchone()


def get_locked_conflicts(
    conn: psycopg.Connection,
    machine_ids: list[int],
    operator_id: int,
    win_start: datetime,
    win_end: datetime,
    exclude_booking_id: int | None = None,
) -> list[dict]:
    sql = """
        SELECT b.id, b.machine_id, b.tractor_id, b.operator_id, b.start_at, b.end_at, f.village_id
        FROM bookings b
        JOIN fields f ON b.field_id = f.id
        WHERE b.status IN ('booked', 'in_progress')
          AND b.start_at < %s
          AND b.end_at > %s
          AND (
              b.machine_id = ANY(%s)
              OR b.tractor_id = ANY(%s)
              OR b.operator_id = %s
          )
    """
    params: list = [win_end, win_start, machine_ids, machine_ids, operator_id]
    if exclude_booking_id is not None:
        sql += " AND b.id != %s"
        params.append(exclude_booking_id)

    with conn.cursor() as cur:
        cur.execute(sql, tuple(params))
        return cur.fetchall()


def get_next_queue_no(conn: psycopg.Connection, day_start: datetime, day_end: datetime) -> int:
    sql = """
        SELECT COALESCE(MAX(queue_no), 0) + 1 AS next_q
        FROM bookings
        WHERE start_at >= %s AND start_at < %s
    """
    with conn.cursor() as cur:
        cur.execute(sql, (day_start, day_end))
        return int(cur.fetchone()["next_q"])


def insert_booking(
    conn: psycopg.Connection,
    *,
    farmer_id: int,
    field_id: int,
    machine_type_id: int,
    machine_id: int,
    tractor_id: int | None,
    operator_id: int,
    crop: str | None,
    start_at: datetime,
    end_at: datetime,
    rate: Decimal,
    group_discount_pct: Decimal,
    job_code: str,
    queue_no: int,
    created_by: int,
) -> dict:
    sql = """
        INSERT INTO bookings (
            farmer_id, field_id, machine_type_id, machine_id, tractor_id,
            operator_id, crop, start_at, end_at, rate, group_discount_pct, status,
            job_code, queue_no, created_by
        )
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, 'booked', %s, %s, %s)
        RETURNING id
    """
    with conn.cursor() as cur:
        cur.execute(
            sql,
            (
                farmer_id,
                field_id,
                machine_type_id,
                machine_id,
                tractor_id,
                operator_id,
                crop,
                start_at,
                end_at,
                rate,
                group_discount_pct,
                job_code,
                queue_no,
                created_by,
            ),
        )
        new_id = cur.fetchone()["id"]
    return get_booking_detail(conn, new_id)


def get_booking_detail(
    conn: psycopg.Connection, booking_id: int, condition: str = "TRUE", values: list | tuple = ()
) -> dict | None:
    sql = SELECT_BOOKING + f" WHERE bookings.id = %s AND {condition}"
    with conn.cursor() as cur:
        cur.execute(sql, (booking_id, *values))
        return cur.fetchone()


def list_bookings(
    conn: psycopg.Connection,
    condition: str,
    values: list,
    *,
    farmer_id: int | None = None,
    status: str | None = None,
    day_start: datetime | None = None,
    day_end: datetime | None = None,
) -> list[dict]:
    sql = SELECT_BOOKING + f" WHERE {condition}"
    params: list = [*values]
    if farmer_id is not None:
        sql += " AND bookings.farmer_id = %s"
        params.append(farmer_id)
    if status is not None:
        sql += " AND bookings.status = %s"
        params.append(status)
    if day_start is not None and day_end is not None:
        sql += " AND bookings.start_at >= %s AND bookings.start_at < %s"
        params.extend([day_start, day_end])

    sql += " ORDER BY bookings.start_at DESC"
    with conn.cursor() as cur:
        cur.execute(sql, tuple(params))
        return cur.fetchall()


def update_booking_schedule(
    conn: psycopg.Connection,
    booking_id: int,
    machine_id: int,
    tractor_id: int | None,
    operator_id: int,
    start_at: datetime,
    end_at: datetime,
    queue_no: int,
) -> dict:
    sql = """
        UPDATE bookings
        SET machine_id = %s, tractor_id = %s, operator_id = %s, start_at = %s, end_at = %s,
            queue_no = %s
        WHERE id = %s
    """
    with conn.cursor() as cur:
        cur.execute(
            sql, (machine_id, tractor_id, operator_id, start_at, end_at, queue_no, booking_id)
        )
    return get_booking_detail(conn, booking_id)


def cancel_booking(conn: psycopg.Connection, booking_id: int) -> dict:
    sql = "UPDATE bookings SET status = 'cancelled' WHERE id = %s"
    with conn.cursor() as cur:
        cur.execute(sql, (booking_id,))
    return get_booking_detail(conn, booking_id)


def list_schedule_machines(conn: psycopg.Connection) -> list[dict]:
    sql = """
        SELECT m.id, m.code
        FROM machines m
        JOIN machine_types mt ON m.type_id = mt.id
        WHERE mt.is_small_tool = FALSE
        ORDER BY m.code
    """
    with conn.cursor() as cur:
        cur.execute(sql)
        return cur.fetchall()


def list_schedule_day_bookings(
    conn: psycopg.Connection,
    day_start: datetime,
    day_end: datetime,
    condition: str,
    values: list,
) -> list[dict]:
    sql = SELECT_BOOKING + f"""
        WHERE bookings.start_at >= %s
          AND bookings.start_at < %s
          AND bookings.status != 'cancelled'
          AND {condition}
        ORDER BY bookings.queue_no ASC, bookings.created_at ASC
    """
    with conn.cursor() as cur:
        cur.execute(sql, (day_start, day_end, *values))
        return cur.fetchall()

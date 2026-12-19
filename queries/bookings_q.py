from datetime import datetime
from decimal import Decimal

import psycopg


def get_field_by_id(conn: psycopg.Connection, field_id: int) -> dict | None:
    sql = "SELECT id, farmer_id, village_id, name, acres FROM fields WHERE id = %s"
    with conn.cursor() as cur:
        cur.execute(sql, (field_id,))
        return cur.fetchone()


def get_active_farmer(conn: psycopg.Connection, farmer_id: int) -> dict | None:
    sql = "SELECT id, name, phone FROM users WHERE id = %s AND is_active = TRUE"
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
        SELECT u.id, u.name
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


def lock_machines_for_update(conn: psycopg.Connection, machine_ids: list[int]) -> list[dict]:
    sql = """
        SELECT id, status, engine_hours, service_due_at_hours
        FROM machines
        WHERE id = ANY(%s)
        ORDER BY id
        FOR UPDATE
    """
    with conn.cursor() as cur:
        cur.execute(sql, (sorted(machine_ids),))
        return cur.fetchall()


def lock_operator_for_update(conn: psycopg.Connection, operator_id: int) -> dict | None:
    sql = """
        SELECT id
        FROM users
        WHERE id = %s AND is_active = TRUE AND on_leave = FALSE
        FOR UPDATE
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
    job_code: str,
    queue_no: int,
    created_by: int,
) -> dict:
    sql = """
        INSERT INTO bookings (
            farmer_id, field_id, machine_type_id, machine_id, tractor_id,
            operator_id, crop, start_at, end_at, rate, status,
            job_code, queue_no, created_by
        )
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, 'booked', %s, %s, %s)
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
                job_code,
                queue_no,
                created_by,
            ),
        )
        new_id = cur.fetchone()["id"]
    return get_booking_detail(conn, new_id)


def close_callback_with_booking(conn: psycopg.Connection, callback_id: int, booking_id: int) -> None:
    sql = """
        UPDATE callbacks
        SET status = 'done', booking_id = %s
        WHERE id = %s AND status = 'open'
    """
    with conn.cursor() as cur:
        cur.execute(sql, (booking_id, callback_id))


def get_booking_detail(
    conn: psycopg.Connection, booking_id: int, owner_farmer_id: int | None = None
) -> dict | None:
    sql = """
        SELECT
            b.id, b.farmer_id, b.field_id, b.machine_type_id, b.machine_id,
            b.tractor_id, b.operator_id, b.crop, b.start_at, b.end_at,
            b.rate, b.status, b.job_code, b.queue_no, b.created_by, b.created_at,
            u_f.name AS farmer_name,
            u_f.phone AS farmer_phone,
            u_op.name AS operator_name,
            m.code AS machine_code,
            f.name AS field_name,
            f.village_id,
            v.name AS village_name
        FROM bookings b
        JOIN users u_f ON b.farmer_id = u_f.id
        LEFT JOIN users u_op ON b.operator_id = u_op.id
        JOIN machines m ON b.machine_id = m.id
        JOIN fields f ON b.field_id = f.id
        JOIN villages v ON f.village_id = v.id
        WHERE b.id = %s
    """
    params: list = [booking_id]
    if owner_farmer_id is not None:
        sql += " AND b.farmer_id = %s"
        params.append(owner_farmer_id)

    with conn.cursor() as cur:
        cur.execute(sql, tuple(params))
        return cur.fetchone()


def list_bookings(
    conn: psycopg.Connection,
    *,
    farmer_id: int | None = None,
    status: str | None = None,
    day_start: datetime | None = None,
    day_end: datetime | None = None,
) -> list[dict]:
    sql = """
        SELECT
            b.id, b.farmer_id, b.field_id, b.machine_type_id, b.machine_id,
            b.tractor_id, b.operator_id, b.crop, b.start_at, b.end_at,
            b.rate, b.status, b.job_code, b.queue_no, b.created_by, b.created_at,
            u_f.name AS farmer_name,
            u_op.name AS operator_name,
            m.code AS machine_code,
            f.name AS field_name,
            v.name AS village_name
        FROM bookings b
        JOIN users u_f ON b.farmer_id = u_f.id
        LEFT JOIN users u_op ON b.operator_id = u_op.id
        JOIN machines m ON b.machine_id = m.id
        JOIN fields f ON b.field_id = f.id
        JOIN villages v ON f.village_id = v.id
        WHERE 1=1
    """
    params: list = []
    if farmer_id is not None:
        sql += " AND b.farmer_id = %s"
        params.append(farmer_id)
    if status is not None:
        sql += " AND b.status = %s"
        params.append(status)
    if day_start is not None and day_end is not None:
        sql += " AND b.start_at >= %s AND b.start_at < %s"
        params.extend([day_start, day_end])

    sql += " ORDER BY b.start_at DESC"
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
) -> dict:
    sql = """
        UPDATE bookings
        SET machine_id = %s, tractor_id = %s, operator_id = %s, start_at = %s, end_at = %s
        WHERE id = %s
    """
    with conn.cursor() as cur:
        cur.execute(sql, (machine_id, tractor_id, operator_id, start_at, end_at, booking_id))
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
    farmer_id: int | None = None,
) -> list[dict]:
    sql = """
        SELECT
            b.id, b.farmer_id, b.field_id, b.machine_type_id, b.machine_id,
            b.tractor_id, b.operator_id, b.crop, b.start_at, b.end_at,
            b.rate, b.status, b.job_code, b.queue_no, b.created_by, b.created_at,
            u_f.name AS farmer_name,
            u_op.name AS operator_name,
            m.code AS machine_code,
            f.name AS field_name,
            v.name AS village_name
        FROM bookings b
        JOIN users u_f ON b.farmer_id = u_f.id
        LEFT JOIN users u_op ON b.operator_id = u_op.id
        JOIN machines m ON b.machine_id = m.id
        JOIN fields f ON b.field_id = f.id
        JOIN villages v ON f.village_id = v.id
        WHERE b.start_at >= %s
          AND b.start_at < %s
          AND b.status != 'cancelled'
    """
    params: list = [day_start, day_end]
    if farmer_id is not None:
        sql += " AND b.farmer_id = %s"
        params.append(farmer_id)

    sql += " ORDER BY b.queue_no ASC, b.created_at ASC"
    with conn.cursor() as cur:
        cur.execute(sql, tuple(params))
        return cur.fetchall()
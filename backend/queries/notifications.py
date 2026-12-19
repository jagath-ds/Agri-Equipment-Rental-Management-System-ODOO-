from datetime import datetime

import psycopg


def insert_notification(
    conn: psycopg.Connection,
    user_id: int,
    booking_id: int | None,
    notif_type: str,
    text_hi: str,
    text_en: str,
) -> dict:
    sql = """
        INSERT INTO notifications (user_id, booking_id, type, text_hi, text_en)
        VALUES (%s, %s, %s, %s, %s)
        RETURNING id, user_id, booking_id, type, text_hi, text_en, response, is_read, created_at
    """
    with conn.cursor() as cur:
        cur.execute(sql, (user_id, booking_id, notif_type, text_hi, text_en))
        return cur.fetchone()


def list_notifications(conn: psycopg.Connection, condition: str, values: list) -> list[dict]:
    sql = f"""
        SELECT id, user_id, booking_id, type, text_hi, text_en, response, is_read, created_at
        FROM notifications
        WHERE {condition}
        ORDER BY created_at DESC
    """
    with conn.cursor() as cur:
        cur.execute(sql, values)
        return cur.fetchall()


def respond_notification(
    conn: psycopg.Connection,
    notification_id: int,
    user_id: int,
    response: str,
) -> dict | None:
    sql = """
        UPDATE notifications
        SET response = %s, is_read = TRUE
        WHERE id = %s AND user_id = %s
        RETURNING id, user_id, booking_id, type, text_hi, text_en, response, is_read, created_at
    """
    with conn.cursor() as cur:
        cur.execute(sql, (response, notification_id, user_id))
        return cur.fetchone()


def get_bookings_for_rain_alert(
    conn: psycopg.Connection,
    village_ids: list[int],
    day_start: datetime,
    day_end: datetime,
) -> list[dict]:
    sql = """
        SELECT b.id AS booking_id, b.farmer_id, u.phone AS farmer_phone
        FROM bookings b
        JOIN fields f ON b.field_id = f.id
        JOIN users u ON b.farmer_id = u.id
        WHERE f.village_id = ANY(%s)
          AND b.start_at >= %s
          AND b.start_at < %s
          AND b.status IN ('booked', 'in_progress')
    """
    with conn.cursor() as cur:
        cur.execute(sql, (village_ids, day_start, day_end))
        return cur.fetchall()


def get_rain_alert_status(
    conn: psycopg.Connection,
    day_start: datetime,
    day_end: datetime,
) -> list[dict]:
    sql = """
        SELECT
            n.id AS notification_id,
            b.id AS booking_id,
            u.id AS farmer_id,
            u.name AS farmer_name,
            u.phone,
            f.village_id,
            n.response
        FROM notifications n
        JOIN bookings b ON n.booking_id = b.id
        JOIN users u ON n.user_id = u.id
        JOIN fields f ON b.field_id = f.id
        WHERE n.type = 'rain'
          AND b.start_at >= %s
          AND b.start_at < %s
        ORDER BY n.created_at DESC
    """
    with conn.cursor() as cur:
        cur.execute(sql, (day_start, day_end))
        return cur.fetchall()


def get_upcoming_bookings_for_machine(conn: psycopg.Connection, machine_id: int) -> list[dict]:
    sql = """
        SELECT b.id AS booking_id, b.farmer_id, u.phone AS farmer_phone, m.code AS machine_code
        FROM bookings b
        JOIN users u ON b.farmer_id = u.id
        JOIN machines m ON m.id = %s
        WHERE b.status = 'booked'
          AND (b.machine_id = %s OR b.tractor_id = %s)
    """
    with conn.cursor() as cur:
        cur.execute(sql, (machine_id, machine_id, machine_id))
        return cur.fetchall()


def get_booking_farmer(conn: psycopg.Connection, booking_id: int) -> dict | None:
    sql = """
        SELECT b.id AS booking_id, b.farmer_id, u.phone AS farmer_phone
        FROM bookings b
        JOIN users u ON b.farmer_id = u.id
        WHERE b.id = %s
    """
    with conn.cursor() as cur:
        cur.execute(sql, (booking_id,))
        return cur.fetchone()

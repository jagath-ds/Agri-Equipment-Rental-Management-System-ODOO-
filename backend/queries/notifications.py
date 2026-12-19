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
        ORDER BY created_at DESC, id DESC
    """
    with conn.cursor() as cur:
        cur.execute(sql, values)
        return cur.fetchall()


def settle_alerts(
    conn: psycopg.Connection,
    booking_id: int,
    response: str,
    types: tuple[str, ...] = ("rain", "repair"),
) -> None:
    sql = """
        UPDATE notifications
        SET response = %s, is_read = TRUE
        WHERE booking_id = %s AND type = ANY(%s) AND response IS NULL
    """
    with conn.cursor() as cur:
        cur.execute(sql, (response, booking_id, list(types)))


def mark_read(conn: psycopg.Connection, notification_id: int, user_id: int) -> dict | None:
    sql = """
        UPDATE notifications
        SET is_read = TRUE
        WHERE id = %s AND user_id = %s
        RETURNING id, user_id, booking_id, type, text_hi, text_en, response, is_read, created_at
    """
    with conn.cursor() as cur:
        cur.execute(sql, (notification_id, user_id))
        return cur.fetchone()


def find_message_farmers(
    conn: psycopg.Connection, farmer_id: int | None, village_id: int | None
) -> list[dict]:
    sql = """
        SELECT users.id, users.phone
        FROM users
        JOIN roles ON roles.id = users.role_id
        WHERE roles.name = 'farmer' AND users.is_active
          AND (users.id = %s
               OR users.village_id = %s
               OR EXISTS (SELECT 1 FROM fields
                          WHERE fields.farmer_id = users.id AND fields.village_id = %s))
        ORDER BY users.id
    """
    with conn.cursor() as cur:
        cur.execute(sql, (farmer_id, village_id, village_id))
        return cur.fetchall()


def find_notification(
    conn: psycopg.Connection, notification_id: int, user_id: int
) -> dict | None:
    sql = "SELECT id, type, booking_id FROM notifications WHERE id = %s AND user_id = %s"
    with conn.cursor() as cur:
        cur.execute(sql, (notification_id, user_id))
        return cur.fetchone()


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
    today: datetime,
    text_hi: str,
) -> list[dict]:
    sql = """
        SELECT b.id AS booking_id, b.farmer_id, u.phone AS farmer_phone
        FROM bookings b
        JOIN fields f ON b.field_id = f.id
        JOIN users u ON b.farmer_id = u.id
        WHERE f.village_id = ANY(%s)
          AND b.start_at >= %s
          AND b.start_at < %s
          AND b.status = 'booked'
          AND NOT EXISTS (
              SELECT 1 FROM notifications n
              WHERE n.user_id = b.farmer_id
                AND n.booking_id = b.id
                AND n.type = 'rain'
                AND n.text_hi = %s
                AND n.created_at >= %s
          )
        ORDER BY b.id
    """
    with conn.cursor() as cur:
        cur.execute(sql, (village_ids, day_start, day_end, text_hi, today))
        return cur.fetchall()


def get_rain_alert_status(
    conn: psycopg.Connection,
    day_start: datetime,
    day_end: datetime,
) -> list[dict]:
    sql = """
        SELECT DISTINCT ON (b.id)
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
          AND (n.response IS NOT NULL OR b.status = 'booked')
          AND b.start_at >= %s
          AND b.start_at < %s
        ORDER BY b.id, n.id DESC
    """
    with conn.cursor() as cur:
        cur.execute(sql, (day_start, day_end))
        return cur.fetchall()


def get_bookings_hit_by_breakdown(conn: psycopg.Connection, machine_id: int) -> list[dict]:
    sql = """
        SELECT b.id AS booking_id, b.farmer_id, b.status, u.phone AS farmer_phone
        FROM bookings b
        JOIN users u ON b.farmer_id = u.id
        WHERE (b.status = 'in_progress' OR (b.status = 'booked' AND b.end_at > now()))
          AND (b.machine_id = %s OR b.tractor_id = %s)
        ORDER BY b.id
    """
    with conn.cursor() as cur:
        cur.execute(sql, (machine_id, machine_id))
        return cur.fetchall()


def list_office_user_ids(conn: psycopg.Connection) -> list[int]:
    sql = """
        SELECT users.id
        FROM users
        JOIN roles ON roles.id = users.role_id
        WHERE roles.name IN ('staff', 'owner') AND users.is_active
        ORDER BY users.id
    """
    with conn.cursor() as cur:
        cur.execute(sql)
        return [row["id"] for row in cur.fetchall()]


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

"""Diesel entry repository; no reporting queries beyond record filtering."""

INSERT_DIESEL_SQL = """
INSERT INTO diesel_entries (machine_id, booking_id, litres, cost, added_by, created_at)
VALUES (%s, %s, %s, %s, %s, %s)
RETURNING id, machine_id, booking_id, litres, cost, added_by, created_at
"""

LIST_DIESEL_SQL = """
SELECT id, machine_id, booking_id, litres, cost, added_by, created_at
FROM diesel_entries
WHERE machine_id = %s
ORDER BY created_at DESC, id DESC
"""

LIST_OWN_DIESEL_SQL = """
SELECT id, machine_id, booking_id, litres, cost, added_by, created_at
FROM diesel_entries
WHERE added_by = %s
ORDER BY created_at DESC, id DESC
"""

LIST_ALL_DIESEL_SQL = """
SELECT id, machine_id, booking_id, litres, cost, added_by, created_at
FROM diesel_entries
ORDER BY created_at DESC, id DESC
"""

BOOKING_MACHINE_SQL = """
SELECT id, machine_id, tractor_id, operator_id FROM bookings WHERE id = %s FOR UPDATE
"""


def insert_diesel_entry(conn, entry, actor_id: int):
    return conn.execute(
        INSERT_DIESEL_SQL,
        (entry.machine_id, entry.booking_id, entry.litres, entry.cost, actor_id, entry.recorded_at),
    ).fetchone()


def list_machine_diesel(conn, machine_id: int):
    return conn.execute(LIST_DIESEL_SQL, (machine_id,)).fetchall()


def list_own_diesel(conn, operator_id: int):
    return conn.execute(LIST_OWN_DIESEL_SQL, (operator_id,)).fetchall()


def list_all_diesel(conn):
    return conn.execute(LIST_ALL_DIESEL_SQL).fetchall()


def lock_booking_machine(conn, booking_id: int):
    return conn.execute(BOOKING_MACHINE_SQL, (booking_id,)).fetchone()

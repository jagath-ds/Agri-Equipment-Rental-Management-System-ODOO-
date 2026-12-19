"""Direct Psycopg bill reads and writes for Member 3 services."""

INSERT_BOOKING_BILL_SQL = """
INSERT INTO bills (farmer_id, booking_id, description, qty, unit, rate,
                   discount, amount, paid_amount, status)
VALUES (%s, %s, %s, %s, %s, %s, %s, %s, 0, 'unpaid')
RETURNING id, farmer_id, booking_id, description, qty, unit, rate,
          discount, amount, paid_amount, status, created_at
"""

INSERT_TOOL_BILL_SQL = """
INSERT INTO bills (farmer_id, tool_rental_id, description, qty, unit, rate,
                   discount, amount, paid_amount, status)
VALUES (%s, %s, %s, %s, 'day', %s, 0, %s, 0, %s)
RETURNING id, farmer_id, tool_rental_id, description, qty, unit, rate,
          discount, amount, paid_amount, status, created_at
"""

LOCK_BILL_SQL = """
SELECT id, farmer_id, booking_id, tool_rental_id, amount, paid_amount, status
FROM bills
WHERE id = %s
FOR UPDATE
"""

LIST_FARMER_BILLS_SQL = """
SELECT id, booking_id, tool_rental_id, description, qty, unit, rate,
       discount, amount, paid_amount, status, created_at
FROM bills
WHERE farmer_id = %s
ORDER BY created_at DESC, id DESC
"""

LIST_ALL_BILLS_SQL = """
SELECT id, farmer_id, booking_id, tool_rental_id, description, qty, unit,
       rate, discount, amount, paid_amount, status, created_at
FROM bills
ORDER BY created_at DESC, id DESC
"""

GET_FARMER_BILL_SQL = """
SELECT id, booking_id, tool_rental_id, description, qty, unit, rate,
       discount, amount, paid_amount, status, created_at
FROM bills
WHERE id = %s AND farmer_id = %s
"""

GET_AUTHORIZED_BILL_SQL = """
SELECT id, farmer_id, booking_id, tool_rental_id, description, qty, unit,
       rate, discount, amount, paid_amount, status, created_at
FROM bills
WHERE id = %s
"""

LOCK_BILL_FOR_REMINDER_SQL = """
SELECT id, farmer_id, booking_id, amount, paid_amount, status
FROM bills
WHERE id = %s
FOR UPDATE
"""

INSERT_BILL_REMINDER_SQL = """
INSERT INTO notifications (user_id, booking_id, type, text_hi, text_en)
VALUES (%s, %s, 'bill_reminder', %s, %s)
RETURNING id, user_id, booking_id, type, text_hi, text_en, is_read, created_at
"""


def insert_booking_bill(conn, *, farmer_id, booking_id, description, qty, unit, rate, discount, amount):
    return conn.execute(
        INSERT_BOOKING_BILL_SQL,
        (farmer_id, booking_id, description, qty, unit, rate, discount, amount),
    ).fetchone()


def insert_tool_bill(conn, *, farmer_id, rental_id, description, booked_days, rate, amount, status):
    return conn.execute(
        INSERT_TOOL_BILL_SQL,
        (farmer_id, rental_id, description, booked_days, rate, amount, status),
    ).fetchone()


def lock_bill(conn, bill_id: int):
    return conn.execute(LOCK_BILL_SQL, (bill_id,)).fetchone()


def list_farmer_bills(conn, farmer_id: int):
    return conn.execute(LIST_FARMER_BILLS_SQL, (farmer_id,)).fetchall()


def list_all_bills(conn):
    return conn.execute(LIST_ALL_BILLS_SQL).fetchall()


def get_farmer_bill(conn, bill_id: int, farmer_id: int):
    return conn.execute(GET_FARMER_BILL_SQL, (bill_id, farmer_id)).fetchone()


def get_authorized_bill(conn, bill_id: int):
    return conn.execute(GET_AUTHORIZED_BILL_SQL, (bill_id,)).fetchone()


def lock_bill_for_reminder(conn, bill_id: int):
    return conn.execute(LOCK_BILL_FOR_REMINDER_SQL, (bill_id,)).fetchone()


def insert_bill_reminder(conn, farmer_id: int, booking_id: int | None, text_hi: str, text_en: str):
    return conn.execute(INSERT_BILL_REMINDER_SQL, (farmer_id, booking_id, text_hi, text_en)).fetchone()

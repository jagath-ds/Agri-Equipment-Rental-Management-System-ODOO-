INSERT_BILL_SQL = """
    INSERT INTO bills (farmer_id, booking_id, tool_rental_id, description, qty, unit, rate,
                       discount, amount, status)
    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
    RETURNING id
"""

SELECT_BILL = """
    SELECT id, farmer_id, booking_id, tool_rental_id, description, qty, unit, rate,
           discount, amount, paid_amount, amount - paid_amount AS due_amount, status, created_at
    FROM bills
"""

LOCK_BILL_SQL = """
    SELECT bills.id, bills.farmer_id, bills.booking_id, bills.amount, bills.paid_amount,
           users.phone AS farmer_phone
    FROM bills
    JOIN users ON users.id = bills.farmer_id
    WHERE bills.id = %s
    FOR NO KEY UPDATE OF bills
"""


def insert_bill(
    conn, *, farmer_id, description, qty, unit, rate, amount, discount=0,
    booking_id=None, tool_rental_id=None,
):
    values = (
        farmer_id, booking_id, tool_rental_id, description, qty, unit, rate, discount, amount,
        "unpaid" if amount else "paid",
    )
    return find_bill(conn, conn.execute(INSERT_BILL_SQL, values).fetchone()["id"])


def lock_bill(conn, bill_id):
    return conn.execute(LOCK_BILL_SQL, (bill_id,)).fetchone()


def find_bill(conn, bill_id, farmer_id=None):
    return conn.execute(
        SELECT_BILL + " WHERE id = %s AND (%s::integer IS NULL OR farmer_id = %s)",
        (bill_id, farmer_id, farmer_id),
    ).fetchone()


def list_bills(conn, farmer_id):
    return conn.execute(
        SELECT_BILL
        + " WHERE (%s::integer IS NULL OR farmer_id = %s) ORDER BY created_at DESC, id DESC",
        (farmer_id, farmer_id),
    ).fetchall()

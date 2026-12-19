INSERT_BILL_SQL = """
    INSERT INTO bills (farmer_id, booking_id, tool_rental_id, description, qty, unit, rate,
                       discount, amount, status)
    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
    RETURNING id
"""

SELECT_BILL = """
    SELECT bills.id, bills.farmer_id, users.name AS farmer_name, users.name_hi AS farmer_name_hi,
           users.phone AS farmer_phone, bills.booking_id, bills.tool_rental_id,
           bills.description, bills.qty, bills.unit, bills.rate, bills.discount, bills.amount,
           bills.paid_amount, bills.amount - bills.paid_amount AS due_amount, bills.status,
           bills.created_at,
           job_logs.start_meter AS meter_start, job_logs.end_meter AS meter_end,
           job_logs.acres_covered,
           CASE WHEN bills.unit = 'hour'
                THEN job_logs.end_meter - job_logs.start_meter - job_logs.billable_hours
           END AS stuck_hours,
           tool_rentals.rental_charge, tool_rentals.late_fee, tool_rentals.damage_fee,
           tool_rentals.deposit_applied AS deposit_adjusted
    FROM bills
    JOIN users ON users.id = bills.farmer_id
    LEFT JOIN job_logs ON job_logs.booking_id = bills.booking_id
    LEFT JOIN tool_rentals ON tool_rentals.id = bills.tool_rental_id
"""

FARMERS_WITH_DUES_SQL = """
    SELECT users.id, users.phone
    FROM users
    WHERE EXISTS (SELECT 1 FROM bills
                  WHERE bills.farmer_id = users.id AND bills.amount > bills.paid_amount)
    ORDER BY users.id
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


def list_farmers_with_dues(conn):
    return conn.execute(FARMERS_WITH_DUES_SQL).fetchall()


def lock_bill(conn, bill_id):
    return conn.execute(LOCK_BILL_SQL, (bill_id,)).fetchone()


def find_bill(conn, bill_id, farmer_id=None):
    return conn.execute(
        SELECT_BILL + " WHERE bills.id = %s AND (%s::integer IS NULL OR bills.farmer_id = %s)",
        (bill_id, farmer_id, farmer_id),
    ).fetchone()


def list_bills(conn, farmer_id):
    return conn.execute(
        SELECT_BILL
        + " WHERE (%s::integer IS NULL OR bills.farmer_id = %s)"
        + " ORDER BY bills.created_at DESC, bills.id DESC",
        (farmer_id, farmer_id),
    ).fetchall()

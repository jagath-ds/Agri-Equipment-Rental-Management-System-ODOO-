INSERT_PAYMENT_SQL = """
    INSERT INTO payments (bill_id, amount, mode, received_by)
    VALUES (%s, %s, %s, %s)
    RETURNING id, bill_id, amount, mode, received_by, created_at
"""

UPDATE_BILL_PAYMENT_SQL = "UPDATE bills SET paid_amount = %s, status = %s WHERE id = %s"

LIST_PAYMENTS_SQL = """
    SELECT payments.id, payments.bill_id, payments.amount, payments.mode,
           payments.received_by, payments.created_at, bills.farmer_id,
           users.name AS farmer_name, users.name_hi AS farmer_name_hi
    FROM payments
    JOIN bills ON bills.id = payments.bill_id
    JOIN users ON users.id = bills.farmer_id
    WHERE (%s::integer IS NULL OR bills.farmer_id = %s)
    ORDER BY payments.created_at DESC, payments.id DESC
"""


def insert_payment(conn, bill_id, amount, mode, received_by):
    return conn.execute(INSERT_PAYMENT_SQL, (bill_id, amount, mode, received_by)).fetchone()


def update_bill_payment(conn, bill_id, paid_amount, status):
    conn.execute(UPDATE_BILL_PAYMENT_SQL, (paid_amount, status, bill_id))


def list_payments(conn, farmer_id):
    return conn.execute(LIST_PAYMENTS_SQL, (farmer_id, farmer_id)).fetchall()

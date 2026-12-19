"""Parameterized payment inserts and locked bill balance updates."""

INSERT_PAYMENT_SQL = """
INSERT INTO payments (bill_id, amount, mode, received_by)
VALUES (%s, %s, %s, %s)
RETURNING id, bill_id, amount, mode, received_by, created_at
"""

UPDATE_BILL_PAYMENT_SQL = """
UPDATE bills
SET paid_amount = %s, status = %s
WHERE id = %s
RETURNING id, amount, paid_amount, status
"""

LIST_PAYMENTS_SQL = """
SELECT p.id, p.bill_id, p.amount, p.mode, p.received_by, p.created_at,
       b.farmer_id
FROM payments AS p JOIN bills AS b ON b.id = p.bill_id
ORDER BY p.created_at DESC, p.id DESC
"""

LIST_FARMER_PAYMENTS_SQL = """
SELECT p.id, p.bill_id, p.amount, p.mode, p.received_by, p.created_at,
       b.farmer_id
FROM payments AS p JOIN bills AS b ON b.id = p.bill_id
WHERE b.farmer_id = %s
ORDER BY p.created_at DESC, p.id DESC
"""


def insert_payment(conn, bill_id: int, amount, mode: str, received_by: int):
    return conn.execute(INSERT_PAYMENT_SQL, (bill_id, amount, mode, received_by)).fetchone()


def update_bill_payment(conn, bill_id: int, paid_amount, status: str):
    return conn.execute(UPDATE_BILL_PAYMENT_SQL, (paid_amount, status, bill_id)).fetchone()


def list_payments(conn):
    return conn.execute(LIST_PAYMENTS_SQL).fetchall()


def list_farmer_payments(conn, farmer_id: int):
    return conn.execute(LIST_FARMER_PAYMENTS_SQL, (farmer_id,)).fetchall()

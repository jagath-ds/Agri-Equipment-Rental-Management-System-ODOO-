SELECT_FINANCE = """
    SELECT finances.id, finances.type, finances.machine_id, machines.code AS machine_code,
           finances.title, finances.amount, finances.interest_part, finances.due_date,
           finances.status, finances.paid_at
    FROM finances
    LEFT JOIN machines ON machines.id = finances.machine_id
"""


def list_finances(conn):
    return conn.execute(SELECT_FINANCE + " ORDER BY finances.due_date, finances.id").fetchall()


def find_finance(conn, finance_id):
    return conn.execute(SELECT_FINANCE + " WHERE finances.id = %s", (finance_id,)).fetchone()

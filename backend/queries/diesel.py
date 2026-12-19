INSERT_DIESEL_SQL = """
    INSERT INTO diesel_entries (machine_id, booking_id, litres, cost, added_by, created_at)
    VALUES (%s, %s, %s, %s, %s, %s)
    RETURNING id, machine_id, booking_id, litres, cost, added_by, created_at
"""

LIST_DIESEL_SQL = """
    SELECT diesel_entries.id, diesel_entries.machine_id, machines.code AS machine_code,
           diesel_entries.booking_id, diesel_entries.litres, diesel_entries.cost,
           diesel_entries.added_by, diesel_entries.created_at
    FROM diesel_entries
    JOIN machines ON machines.id = diesel_entries.machine_id
    WHERE (%s::integer IS NULL OR diesel_entries.added_by = %s)
    ORDER BY diesel_entries.created_at DESC, diesel_entries.id DESC
"""


def insert_diesel(conn, entry, added_by):
    values = (
        entry.machine_id, entry.booking_id, entry.litres, entry.cost, added_by, entry.recorded_at,
    )
    return conn.execute(INSERT_DIESEL_SQL, values).fetchone()


def list_diesel(conn, operator_id):
    return conn.execute(LIST_DIESEL_SQL, (operator_id, operator_id)).fetchall()

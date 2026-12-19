LOCK_MACHINE_SQL = """
    SELECT machines.id, machines.code, machines.status, machines.engine_hours,
           machines.service_due_at_hours, machine_types.service_interval_hours
    FROM machines
    JOIN machine_types ON machine_types.id = machines.type_id
    WHERE machines.id = %s
    FOR NO KEY UPDATE OF machines
"""

COUNT_OPEN_WORK_SQL = """
    SELECT
        (SELECT COUNT(*) FROM repairs
         WHERE machine_id = %(id)s AND status = 'open' AND type = 'breakdown') AS breakdowns,
        (SELECT COUNT(*) FROM repairs
         WHERE machine_id = %(id)s AND status = 'open' AND type = 'service') AS services,
        (SELECT COUNT(*) FROM bookings
         WHERE (machine_id = %(id)s OR tractor_id = %(id)s) AND status = 'in_progress') AS jobs
"""

LOCK_AFFECTED_BOOKINGS_SQL = """
    SELECT id, farmer_id, operator_id, status
    FROM bookings
    WHERE (machine_id = %s OR tractor_id = %s) AND status IN ('booked', 'in_progress')
    ORDER BY id
    FOR NO KEY UPDATE
"""

INSERT_REPAIR_SQL = """
    INSERT INTO repairs (machine_id, related_booking_id, type, issue, cost, reported_by, created_at)
    VALUES (%s, %s, %s, %s, %s, %s, %s)
    RETURNING id
"""

COMPLETE_REPAIR_SQL = """
    UPDATE repairs
    SET status = 'done', cost = %s, completed_at = %s, completion_details = %s
    WHERE id = %s AND status = 'open'
    RETURNING id
"""

SELECT_REPAIR = """
    SELECT repairs.id, repairs.machine_id, machines.code AS machine_code,
           repairs.related_booking_id, repairs.type, repairs.issue, repairs.cost,
           repairs.status, repairs.reported_by, users.name AS reported_by_name,
           repairs.created_at,
           repairs.completed_at, repairs.completion_details
    FROM repairs
    JOIN machines ON machines.id = repairs.machine_id
    JOIN users ON users.id = repairs.reported_by
"""


def lock_machine(conn, machine_id):
    return conn.execute(LOCK_MACHINE_SQL, (machine_id,)).fetchone()


def count_open_work(conn, machine_id):
    return conn.execute(COUNT_OPEN_WORK_SQL, {"id": machine_id}).fetchone()


def set_machine_status(conn, machine_id, status):
    conn.execute("UPDATE machines SET status = %s WHERE id = %s", (status, machine_id))


def set_service_due(conn, machine_id, hours):
    conn.execute(
        "UPDATE machines SET service_due_at_hours = %s WHERE id = %s", (hours, machine_id)
    )


def lock_affected_bookings(conn, machine_id):
    return conn.execute(LOCK_AFFECTED_BOOKINGS_SQL, (machine_id, machine_id)).fetchall()


def find_running_jobs(conn, machine_id):
    return conn.execute(
        """
        SELECT id, operator_id FROM bookings
        WHERE (machine_id = %s OR tractor_id = %s) AND status = 'in_progress'
        ORDER BY id
        """,
        (machine_id, machine_id),
    ).fetchall()


def insert_repair(conn, machine_id, booking_id, kind, issue, cost, reported_by, reported_at):
    values = (machine_id, booking_id, kind, issue, cost, reported_by, reported_at)
    return conn.execute(INSERT_REPAIR_SQL, values).fetchone()["id"]


def complete_repair(conn, repair_id, cost, completed_at, details):
    values = (cost, completed_at, details, repair_id)
    return conn.execute(COMPLETE_REPAIR_SQL, values).fetchone() is not None


def find_repair(conn, repair_id, reporter_id=None):
    return conn.execute(
        SELECT_REPAIR + " WHERE repairs.id = %s AND (%s::integer IS NULL OR repairs.reported_by = %s)",
        (repair_id, reporter_id, reporter_id),
    ).fetchone()


def list_repairs(conn, reporter_id):
    return conn.execute(
        SELECT_REPAIR
        + """
        WHERE (%s::integer IS NULL OR repairs.reported_by = %s)
        ORDER BY repairs.status DESC, repairs.created_at DESC, repairs.id DESC
        """,
        (reporter_id, reporter_id),
    ).fetchall()

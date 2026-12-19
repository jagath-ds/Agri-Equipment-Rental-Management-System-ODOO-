"""Parameterized repair, service, and machine availability queries."""

LOCK_MACHINE_SQL = """
SELECT m.id, m.code, m.status, m.engine_hours, m.service_due_at_hours,
       mt.service_interval_hours
FROM machines AS m
JOIN machine_types AS mt ON mt.id = m.type_id
WHERE m.id = %s
FOR UPDATE OF m
"""

BOOKING_MACHINE_SQL = "SELECT id, machine_id, tractor_id, operator_id FROM bookings WHERE id = %s"

INSERT_REPAIR_SQL = """
INSERT INTO repairs (machine_id, related_booking_id, type, issue, reported_by, created_at, cost)
VALUES (%s, %s, 'breakdown', %s, %s, %s, %s)
RETURNING id, machine_id, related_booking_id, type, issue, cost, status, reported_by, created_at
"""

LOCK_REPAIR_SQL = """
SELECT id, machine_id, related_booking_id, type, issue, cost, status, reported_by,
       created_at, completed_at, completion_details
FROM repairs
WHERE id = %s AND machine_id = %s
FOR UPDATE
"""

COMPLETE_REPAIR_SQL = """
UPDATE repairs SET status = 'done', cost = %s, completed_at = %s, completion_details = %s
WHERE id = %s AND status = 'open'
RETURNING id, machine_id, type, issue, cost, status, created_at, completed_at, completion_details
"""

OPEN_REPAIR_COUNT_SQL = "SELECT count(*) AS count FROM repairs WHERE machine_id = %s AND status = 'open'"

LIST_REPAIRS_SQL = """
SELECT r.id, r.machine_id, r.related_booking_id, r.type, r.issue, r.cost,
       r.status, r.reported_by, r.created_at, r.completed_at, r.completion_details,
       m.code AS machine_code
FROM repairs AS r JOIN machines AS m ON m.id = r.machine_id
ORDER BY r.status, r.created_at DESC, r.id DESC
"""

LIST_OWN_REPAIRS_SQL = """
SELECT r.id, r.machine_id, r.related_booking_id, r.type, r.issue, r.cost,
       r.status, r.reported_by, r.created_at, r.completed_at, r.completion_details,
       m.code AS machine_code
FROM repairs AS r JOIN machines AS m ON m.id = r.machine_id
WHERE r.reported_by = %s
ORDER BY r.status, r.created_at DESC, r.id DESC
"""

REPAIR_MACHINE_SQL = "SELECT id, machine_id, type, reported_by FROM repairs WHERE id = %s"

LIST_MACHINES_SQL = """
SELECT m.id, m.code, m.status, m.engine_hours, m.service_due_at_hours,
       mt.id AS type_id, mt.name AS type_name, mt.rate, mt.unit,
       mt.is_small_tool, mt.service_interval_hours,
       (m.service_due_at_hours IS NOT NULL AND m.service_due_at_hours - m.engine_hours <= 10) AS service_warning
FROM machines AS m JOIN machine_types AS mt ON mt.id = m.type_id
ORDER BY m.code, m.id
"""

ACTIVE_JOB_COUNT_SQL = """
SELECT count(*) AS count
FROM bookings
WHERE machine_id = %s AND status = 'in_progress'
"""

SET_MACHINE_STATUS_SQL = "UPDATE machines SET status = %s WHERE id = %s RETURNING id, status"

START_SERVICE_SQL = """
INSERT INTO repairs (machine_id, type, issue, reported_by, cost)
VALUES (%s, 'service', %s, %s, %s)
RETURNING id, machine_id, type, issue, cost, status, reported_by, created_at
"""

UPDATE_SERVICE_DUE_SQL = """
UPDATE machines
SET service_due_at_hours = engine_hours + %s
WHERE id = %s
RETURNING id, engine_hours, service_due_at_hours
"""

UPDATE_ENGINE_HOURS_SQL = """
UPDATE machines SET engine_hours = %s
WHERE id = %s
RETURNING id, engine_hours, service_due_at_hours
"""

OPEN_SERVICE_COUNT_SQL = """
SELECT count(*) AS count FROM repairs
WHERE machine_id = %s AND type = 'service' AND status = 'open'
"""


def lock_machine(conn, machine_id: int):
    return conn.execute(LOCK_MACHINE_SQL, (machine_id,)).fetchone()


def booking_machine(conn, booking_id: int):
    return conn.execute(BOOKING_MACHINE_SQL, (booking_id,)).fetchone()


def insert_breakdown_for_booking(conn, machine_id: int, booking_id: int | None, description: str, actor_id: int, reported_at, cost=0):
    return conn.execute(INSERT_REPAIR_SQL, (machine_id, booking_id, description, actor_id, reported_at, cost)).fetchone()


def lock_repair(conn, machine_id: int, repair_id: int):
    return conn.execute(LOCK_REPAIR_SQL, (repair_id, machine_id)).fetchone()


def repair_machine(conn, repair_id: int):
    return conn.execute(REPAIR_MACHINE_SQL, (repair_id,)).fetchone()


def complete_repair_row(conn, repair_id: int, cost, completed_at, details):
    return conn.execute(COMPLETE_REPAIR_SQL, (cost, completed_at, details, repair_id)).fetchone()


def count_open_repairs(conn, machine_id: int) -> int:
    return conn.execute(OPEN_REPAIR_COUNT_SQL, (machine_id,)).fetchone()["count"]


def count_active_jobs(conn, machine_id: int) -> int:
    return conn.execute(ACTIVE_JOB_COUNT_SQL, (machine_id,)).fetchone()["count"]


def set_machine_status(conn, machine_id: int, status: str):
    return conn.execute(SET_MACHINE_STATUS_SQL, (status, machine_id)).fetchone()


def start_service_row(conn, machine_id: int, details: str, actor_id: int, cost=0):
    return conn.execute(START_SERVICE_SQL, (machine_id, details, actor_id, cost)).fetchone()


def set_next_service_due(conn, machine_id: int, service_interval_hours):
    return conn.execute(UPDATE_SERVICE_DUE_SQL, (service_interval_hours, machine_id)).fetchone()


def update_engine_hours(conn, machine_id: int, engine_hours):
    return conn.execute(UPDATE_ENGINE_HOURS_SQL, (engine_hours, machine_id)).fetchone()


def count_open_services(conn, machine_id: int) -> int:
    return conn.execute(OPEN_SERVICE_COUNT_SQL, (machine_id,)).fetchone()["count"]


def affected_bookings(conn, machine_id: int):
    return conn.execute(AFFECTED_BOOKINGS_SQL, (machine_id, machine_id)).fetchall()


def list_repairs(conn):
    return conn.execute(LIST_REPAIRS_SQL).fetchall()


def list_own_repairs(conn, reporter_id: int):
    return conn.execute(LIST_OWN_REPAIRS_SQL, (reporter_id,)).fetchall()


def list_machines(conn):
    return conn.execute(LIST_MACHINES_SQL).fetchall()


AFFECTED_BOOKINGS_SQL = """
SELECT id, farmer_id, operator_id, status
FROM bookings
WHERE (machine_id = %s OR tractor_id = %s) AND status IN ('booked', 'in_progress')
ORDER BY start_at, id
"""

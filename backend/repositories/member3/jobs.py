"""Direct Psycopg queries for Member 3 job execution."""

DAY_PLAN_SQL = """
SELECT b.id AS booking_id, b.farmer_id, b.field_id, b.machine_id,
       b.operator_id, b.start_at, b.end_at, b.rate,
       CASE WHEN jl.paused_at IS NOT NULL AND jl.ended_at IS NULL THEN 'paused' ELSE b.status END AS status,
       b.queue_no,
       f.name AS field_name, f.acres,
       u.name AS farmer_name, m.code AS machine_code,
       mt.name AS machine_type, mt.unit AS billing_unit
FROM bookings AS b
JOIN fields AS f ON f.id = b.field_id
JOIN users AS u ON u.id = b.farmer_id
JOIN machines AS m ON m.id = b.machine_id
JOIN machine_types AS mt ON mt.id = b.machine_type_id
LEFT JOIN job_logs AS jl ON jl.booking_id = b.id
WHERE b.operator_id = %s
  AND b.start_at >= %s
  AND b.start_at < %s
  AND b.status IN ('booked', 'in_progress')
ORDER BY b.start_at, b.queue_no, b.id
"""

GET_OPERATOR_JOB_SQL = """
SELECT b.id AS booking_id, b.farmer_id, b.field_id, b.machine_id,
       b.operator_id, b.start_at, b.end_at, b.rate,
       CASE WHEN jl.paused_at IS NOT NULL AND jl.ended_at IS NULL THEN 'paused' ELSE b.status END AS status,
       b.queue_no,
       f.name AS field_name, f.acres, u.name AS farmer_name,
       m.code AS machine_code, mt.name AS machine_type, mt.unit AS billing_unit,
       jl.started_at, jl.start_meter, jl.ended_at, jl.end_meter,
       jl.acres_covered, jl.photo_path, jl.paused_at, jl.stuck_seconds,
       jl.billable_hours
FROM bookings AS b
JOIN fields AS f ON f.id = b.field_id
JOIN users AS u ON u.id = b.farmer_id
JOIN machines AS m ON m.id = b.machine_id
JOIN machine_types AS mt ON mt.id = b.machine_type_id
LEFT JOIN job_logs AS jl ON jl.booking_id = b.id
WHERE b.id = %s AND b.operator_id = %s
"""

GET_JOB_SQL = """
SELECT b.id AS booking_id, b.farmer_id, b.field_id, b.machine_id,
       b.operator_id, b.start_at, b.end_at, b.rate,
       CASE WHEN jl.paused_at IS NOT NULL AND jl.ended_at IS NULL THEN 'paused' ELSE b.status END AS status,
       b.queue_no,
       f.name AS field_name, f.acres, u.name AS farmer_name,
       m.code AS machine_code, mt.name AS machine_type, mt.unit AS billing_unit,
       jl.started_at, jl.start_meter, jl.ended_at, jl.end_meter,
       jl.acres_covered, jl.photo_path, jl.paused_at, jl.stuck_seconds,
       jl.billable_hours
FROM bookings AS b
JOIN fields AS f ON f.id = b.field_id
JOIN users AS u ON u.id = b.farmer_id
JOIN machines AS m ON m.id = b.machine_id
JOIN machine_types AS mt ON mt.id = b.machine_type_id
LEFT JOIN job_logs AS jl ON jl.booking_id = b.id
WHERE b.id = %s
"""

LOCK_BOOKING_SQL = """
SELECT b.id, b.farmer_id, b.field_id, b.machine_type_id, b.machine_id,
       b.operator_id, b.start_at, b.end_at, b.rate, b.status, b.job_code,
       f.acres AS field_acres, b.group_discount_pct,
       mt.unit AS billing_unit, mt.service_interval_hours,
       m.engine_hours, m.service_due_at_hours, m.status AS machine_status
FROM bookings AS b
JOIN fields AS f ON f.id = b.field_id
JOIN users AS u ON u.id = b.farmer_id
JOIN machine_types AS mt ON mt.id = b.machine_type_id
JOIN machines AS m ON m.id = b.machine_id
WHERE b.id = %s
FOR UPDATE OF b, m
"""

LOCK_JOB_LOG_SQL = """
SELECT id, booking_id, started_at, last_event_at, start_meter, ended_at, end_meter,
       acres_covered, photo_path, paused_at, stuck_minutes,
       stuck_seconds, last_meter_reading, pause_reason, billable_hours
FROM job_logs
WHERE booking_id = %s
FOR UPDATE
"""

INSERT_JOB_LOG_SQL = """
INSERT INTO job_logs (booking_id, started_at, last_event_at, start_meter, last_meter_reading)
VALUES (%s, %s, %s, %s, %s)
RETURNING id, booking_id, started_at, start_meter
"""

PAUSE_JOB_SQL = """
UPDATE job_logs
SET paused_at = %s, last_event_at = %s, pause_reason = %s, last_meter_reading = %s
WHERE id = %s AND paused_at IS NULL AND ended_at IS NULL
RETURNING id, paused_at, pause_reason, last_meter_reading
"""

RESUME_JOB_SQL = """
UPDATE job_logs
SET stuck_seconds = stuck_seconds + %s,
    stuck_minutes = floor((stuck_seconds + %s) / 60)::integer,
    paused_at = NULL,
    last_event_at = %s,
    pause_reason = NULL,
    last_meter_reading = %s
WHERE id = %s AND paused_at IS NOT NULL AND ended_at IS NULL
RETURNING id, stuck_seconds, stuck_minutes, last_meter_reading
"""

COMPLETE_JOB_LOG_SQL = """
UPDATE job_logs
SET ended_at = %s, end_meter = %s, last_meter_reading = %s,
    acres_covered = %s, photo_path = %s,
    paused_at = NULL, pause_reason = NULL,
    stuck_seconds = stuck_seconds + %s,
    stuck_minutes = floor((stuck_seconds + %s) / 60)::integer,
    last_event_at = %s,
    billable_hours = %s
WHERE id = %s AND ended_at IS NULL
RETURNING id, ended_at, end_meter, acres_covered, photo_path,
          stuck_seconds, stuck_minutes, billable_hours
"""

MARK_BOOKING_IN_PROGRESS_SQL = """
UPDATE bookings SET status = 'in_progress'
WHERE id = %s AND status = 'booked'
RETURNING id, status
"""

MARK_BOOKING_DONE_SQL = """
UPDATE bookings SET status = 'done'
WHERE id = %s AND status = 'in_progress'
RETURNING id, status
"""

MARK_MACHINE_BUSY_SQL = "UPDATE machines SET status = 'busy' WHERE id = %s AND status = 'available' RETURNING id, status"

UPDATE_MACHINE_HOURS_SQL = """
UPDATE machines
SET engine_hours = GREATEST(engine_hours, %s)
WHERE id = %s
RETURNING id, engine_hours, service_due_at_hours, status
"""


def fetch_day_plan(conn, operator_id: int, start_utc, end_utc):
    return conn.execute(DAY_PLAN_SQL, (operator_id, start_utc, end_utc)).fetchall()


def fetch_operator_job(conn, booking_id: int, operator_id: int):
    return conn.execute(GET_OPERATOR_JOB_SQL, (booking_id, operator_id)).fetchone()


def fetch_job(conn, booking_id: int):
    return conn.execute(GET_JOB_SQL, (booking_id,)).fetchone()


def lock_booking(conn, booking_id: int):
    return conn.execute(LOCK_BOOKING_SQL, (booking_id,)).fetchone()


def lock_job_log(conn, booking_id: int):
    return conn.execute(LOCK_JOB_LOG_SQL, (booking_id,)).fetchone()


def insert_job_log(conn, booking_id: int, started_at, meter):
    return conn.execute(INSERT_JOB_LOG_SQL, (booking_id, started_at, started_at, meter, meter)).fetchone()


def pause_job_log(conn, job_log_id: int, paused_at, reason: str, meter):
    return conn.execute(PAUSE_JOB_SQL, (paused_at, paused_at, reason, meter, job_log_id)).fetchone()


def resume_job_log(conn, job_log_id: int, elapsed_seconds, resumed_at, meter):
    return conn.execute(RESUME_JOB_SQL, (elapsed_seconds, elapsed_seconds, resumed_at, meter, job_log_id)).fetchone()


def complete_job_log(conn, job_log_id: int, ended_at, meter, acres, photo, open_pause_seconds, billable_hours):
    return conn.execute(
        COMPLETE_JOB_LOG_SQL,
        (ended_at, meter, meter, acres, photo, open_pause_seconds, open_pause_seconds, ended_at, billable_hours, job_log_id),
    ).fetchone()


def mark_booking_in_progress(conn, booking_id: int):
    return conn.execute(MARK_BOOKING_IN_PROGRESS_SQL, (booking_id,)).fetchone()


def mark_booking_done(conn, booking_id: int):
    return conn.execute(MARK_BOOKING_DONE_SQL, (booking_id,)).fetchone()


def mark_machine_busy(conn, machine_id: int):
    return conn.execute(MARK_MACHINE_BUSY_SQL, (machine_id,)).fetchone()


def update_machine_engine_hours(conn, machine_id: int, ending_meter):
    return conn.execute(UPDATE_MACHINE_HOURS_SQL, (ending_meter, machine_id)).fetchone()

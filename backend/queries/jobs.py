SELECT_JOB = """
    SELECT bookings.id AS booking_id, bookings.farmer_id, bookings.field_id,
           bookings.machine_id, bookings.tractor_id, bookings.operator_id,
           bookings.start_at, bookings.end_at, bookings.rate, bookings.crop,
           bookings.queue_no,
           CASE WHEN job_logs.paused_at IS NOT NULL THEN 'paused'
                ELSE bookings.status END AS status,
           fields.name AS field_name, fields.acres, villages.name AS village_name,
           users.name AS farmer_name, users.name_hi AS farmer_name_hi,
           COALESCE(tractors.engine_hours, machines.engine_hours) AS engine_hours,
           machines.code AS machine_code, tractors.code AS tractor_code,
           machine_types.name AS machine_type, machine_types.unit AS billing_unit,
           job_logs.started_at, job_logs.start_meter, job_logs.last_meter_reading,
           job_logs.paused_meter, job_logs.ended_at, job_logs.end_meter,
           job_logs.acres_covered, job_logs.photo_path, job_logs.paused_at,
           job_logs.pause_reason, job_logs.stuck_minutes, job_logs.billable_hours,
           CASE WHEN tractors.status = 'in_repair' THEN tractors.code
                WHEN machines.status = 'in_repair' THEN machines.code END AS blocked_by
    FROM bookings
    JOIN fields ON fields.id = bookings.field_id
    JOIN villages ON villages.id = fields.village_id
    JOIN users ON users.id = bookings.farmer_id
    JOIN machines ON machines.id = bookings.machine_id
    JOIN machine_types ON machine_types.id = bookings.machine_type_id
    LEFT JOIN machines AS tractors ON tractors.id = bookings.tractor_id
    LEFT JOIN job_logs ON job_logs.booking_id = bookings.id
"""

DAY_PLAN_FILTER = """
    WHERE (%s::integer IS NULL OR bookings.operator_id = %s)
      AND (bookings.status = 'in_progress'
           OR (bookings.status = 'booked' AND bookings.start_at >= %s AND bookings.start_at < %s))
    ORDER BY bookings.start_at, bookings.queue_no, bookings.id
"""

LOCK_BOOKING_SQL = """
    SELECT bookings.id, bookings.farmer_id, bookings.machine_id, bookings.tractor_id,
           bookings.operator_id, bookings.rate, bookings.status, bookings.job_code,
           bookings.group_discount_pct,
           fields.acres AS field_acres,
           machines.code AS machine_code,
           machine_types.name AS machine_type, machine_types.unit AS billing_unit
    FROM bookings
    JOIN fields ON fields.id = bookings.field_id
    JOIN machines ON machines.id = bookings.machine_id
    JOIN machine_types ON machine_types.id = bookings.machine_type_id
    WHERE bookings.id = %s
    FOR NO KEY UPDATE OF bookings
"""

LOCK_JOB_LOG_SQL = """
    SELECT id, started_at, start_meter, ended_at, paused_at, pause_reason,
           stuck_seconds, last_event_at, last_meter_reading, paused_meter, photo_path
    FROM job_logs
    WHERE booking_id = %s
    FOR NO KEY UPDATE
"""

INSERT_JOB_LOG_SQL = """
    INSERT INTO job_logs (booking_id, started_at, last_event_at, start_meter, last_meter_reading)
    VALUES (%s, %s, %s, %s, %s)
"""

PAUSE_JOB_SQL = """
    UPDATE job_logs
    SET paused_at = %s, last_event_at = %s, pause_reason = %s, last_meter_reading = %s,
        paused_meter = %s
    WHERE id = %s
"""

STOP_FOR_BREAKDOWN_SQL = """
    UPDATE job_logs
    SET last_event_at = CASE WHEN paused_at IS NULL THEN %s ELSE last_event_at END,
        paused_at = COALESCE(paused_at, %s),
        pause_reason = 'breakdown'
    WHERE booking_id = ANY(%s) AND ended_at IS NULL
"""

RESUME_JOB_SQL = """
    UPDATE job_logs
    SET stuck_seconds = stuck_seconds + %s,
        stuck_minutes = floor((stuck_seconds + %s) / 60),
        paused_at = NULL, pause_reason = NULL, paused_meter = NULL,
        last_event_at = %s, last_meter_reading = %s
    WHERE id = %s
    RETURNING stuck_minutes
"""

COMPLETE_JOB_LOG_SQL = """
    UPDATE job_logs
    SET ended_at = %s, last_event_at = %s, end_meter = %s, last_meter_reading = %s,
        acres_covered = %s, photo_path = COALESCE(photo_path, %s), billable_hours = %s,
        stuck_seconds = %s, stuck_minutes = floor(%s / 60),
        paused_at = NULL, pause_reason = NULL, paused_meter = NULL
    WHERE id = %s
"""

ADD_ENGINE_HOURS_SQL = """
    UPDATE machines
    SET engine_hours = GREATEST(engine_hours + %s, %s)
    WHERE id = %s
"""


def find_day_plan(conn, operator_id, day_start, day_end):
    values = (operator_id, operator_id, day_start, day_end)
    return conn.execute(SELECT_JOB + DAY_PLAN_FILTER, values).fetchall()


def find_job(conn, booking_id, operator_id):
    return conn.execute(
        SELECT_JOB + " WHERE bookings.id = %s AND (%s::integer IS NULL OR bookings.operator_id = %s)",
        (booking_id, operator_id, operator_id),
    ).fetchone()


def lock_booking(conn, booking_id):
    return conn.execute(LOCK_BOOKING_SQL, (booking_id,)).fetchone()


def lock_job_log(conn, booking_id):
    return conn.execute(LOCK_JOB_LOG_SQL, (booking_id,)).fetchone()


def insert_job_log(conn, booking_id, started_at, meter):
    conn.execute(INSERT_JOB_LOG_SQL, (booking_id, started_at, started_at, meter, meter))


def pause_job_log(conn, job_log_id, job):
    values = (
        job.paused_at, job.paused_at, job.pause_reason, job.last_meter_reading,
        job.paused_meter, job_log_id,
    )
    conn.execute(PAUSE_JOB_SQL, values)


def resume_job_log(conn, job_log_id, stuck_seconds, resumed_at, meter):
    values = (stuck_seconds, stuck_seconds, resumed_at, meter, job_log_id)
    return conn.execute(RESUME_JOB_SQL, values).fetchone()["stuck_minutes"]


def complete_job_log(conn, job_log_id, job, stuck_seconds):
    conn.execute(
        COMPLETE_JOB_LOG_SQL,
        (
            job.ended_at, job.ended_at, job.ending_meter, job.ending_meter, job.actual_acres,
            job.photo_reference, job.billable_hours, stuck_seconds, stuck_seconds, job_log_id,
        ),
    )


def has_running_job(conn, operator_id):
    return conn.execute(
        "SELECT 1 FROM bookings WHERE operator_id = %s AND status = 'in_progress' LIMIT 1",
        (operator_id,),
    ).fetchone() is not None


def stop_for_breakdown(conn, booking_ids, stopped_at):
    conn.execute(STOP_FOR_BREAKDOWN_SQL, (stopped_at, stopped_at, booking_ids))


def set_photo(conn, job_log_id, name):
    conn.execute("UPDATE job_logs SET photo_path = %s WHERE id = %s", (name, job_log_id))


def set_booking_status(conn, booking_id, status):
    conn.execute("UPDATE bookings SET status = %s WHERE id = %s", (status, booking_id))


def add_engine_hours(conn, machine_id, hours, meter):
    conn.execute(ADD_ENGINE_HOURS_SQL, (hours, meter, machine_id))

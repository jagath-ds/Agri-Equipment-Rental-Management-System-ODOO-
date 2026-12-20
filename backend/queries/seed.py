def drop_all_tables(conn):
    conn.execute(
        """
        DROP TABLE IF EXISTS
            roles, permissions, villages, users, fields, machine_types, machines,
            bookings, job_logs, diesel_entries, repairs, tool_rentals, bills, payments,
            finances, callbacks, sms_messages, notifications, audit_logs
        CASCADE
        """
    )


def make_base_rows_older(conn, days):
    for table in ("users", "fields", "machines", "villages"):
        conn.execute(
            f"UPDATE {table} SET created_at = now() - make_interval(days => %s)", (days,)
        )


def list_machine_types(conn):
    return conn.execute("SELECT id, name, unit, rate FROM machine_types").fetchall()


def list_machines(conn):
    return conn.execute(
        """
        SELECT machines.id, machines.code, machines.status, machines.engine_hours,
               machine_types.name AS type_name, machine_types.rate
        FROM machines
        JOIN machine_types ON machine_types.id = machines.type_id
        ORDER BY machines.id
        """
    ).fetchall()


def list_people(conn, roles):
    return conn.execute(
        """
        SELECT users.id, users.name, users.on_leave
        FROM users
        JOIN roles ON roles.id = users.role_id
        WHERE roles.name = ANY(%s)
        ORDER BY users.id
        """,
        (roles,),
    ).fetchall()


def list_villages(conn):
    return conn.execute("SELECT id, name FROM villages ORDER BY id").fetchall()


def list_used_days(conn, today):
    return conn.execute(
        """
        SELECT %s::date - bookings.start_at::date AS days_ago, machines.code AS machine,
               tractors.code AS tractor, split_part(users.name, ' ', 1) AS operator
        FROM bookings
        JOIN machines ON machines.id = bookings.machine_id
        LEFT JOIN machines AS tractors ON tractors.id = bookings.tractor_id
        JOIN users ON users.id = bookings.operator_id
        """,
        (today,),
    ).fetchall()


def find_farmer_login(conn):
    return conn.execute(
        """
        SELECT users.password_hash, users.role_id
        FROM users
        JOIN roles ON roles.id = users.role_id
        WHERE roles.name = 'farmer'
        LIMIT 1
        """
    ).fetchone()


def list_farmers_with_fields(conn):
    return conn.execute(
        """
        SELECT DISTINCT ON (users.id)
               users.id, users.name, users.phone, users.preferred_lang, users.group_discount_pct,
               users.created_at, fields.id AS field_id, fields.acres, villages.name AS village
        FROM users
        JOIN fields ON fields.farmer_id = users.id
        JOIN villages ON villages.id = fields.village_id
        ORDER BY users.id, fields.id
        """
    ).fetchall()


def list_job_logs_newest_first(conn):
    return conn.execute(
        """
        SELECT job_logs.id, COALESCE(bookings.tractor_id, bookings.machine_id) AS meter_owner,
               EXTRACT(EPOCH FROM job_logs.ended_at - job_logs.started_at) AS seconds
        FROM job_logs
        JOIN bookings ON bookings.id = job_logs.booking_id
        ORDER BY job_logs.started_at DESC
        """
    ).fetchall()


def save_meters(conn, rows):
    with conn.cursor() as cursor:
        cursor.executemany(
            """
            UPDATE job_logs
            SET start_meter = %s, end_meter = %s, last_meter_reading = %s
            WHERE id = %s
            """,
            rows,
        )


def set_busy(conn, machine_ids):
    conn.execute("UPDATE machines SET status = 'busy' WHERE id = ANY(%s)", (machine_ids,))


def count_rows(conn):
    return conn.execute(
        """
        SELECT (SELECT COUNT(*) FROM users JOIN roles ON roles.id = users.role_id
                WHERE roles.name = 'farmer') AS farmers,
               (SELECT COUNT(*) FROM bookings WHERE status = 'done') AS "finished jobs",
               (SELECT COUNT(*) FROM bookings WHERE status = 'booked') AS "open bookings",
               (SELECT COUNT(*) FROM bills) AS bills,
               (SELECT COUNT(*) FROM payments) AS payments,
               (SELECT COUNT(*) FROM tool_rentals) AS "tool rentals",
               (SELECT COUNT(*) FROM repairs) AS repairs,
               (SELECT COUNT(*) FROM callbacks) AS callbacks,
               (SELECT COUNT(*) FROM sms_messages) AS "SMS messages"
        """
    ).fetchone()


def list_dues(conn):
    rows = conn.execute(
        """
        SELECT farmer_id, SUM(amount - paid_amount) AS due
        FROM bills
        WHERE amount > paid_amount
        GROUP BY farmer_id
        """
    ).fetchall()
    return {row["farmer_id"]: row["due"] for row in rows}

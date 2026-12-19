def ping(conn):
    return conn.execute("SELECT 1 AS ok").fetchone()["ok"] == 1


def count_active_users_by_role(conn):
    return conn.execute(
        """
        SELECT roles.name AS role, COUNT(users.id) AS total
        FROM roles
        LEFT JOIN users ON users.role_id = roles.id AND users.is_active
        GROUP BY roles.id, roles.name
        ORDER BY roles.id
        """
    ).fetchall()


def read_counts(conn):
    return conn.execute(
        """
        SELECT
            (SELECT COUNT(*) FROM bookings
             WHERE start_at >= CURRENT_DATE AND start_at < CURRENT_DATE + 1
               AND status <> 'cancelled') AS bookings_today,
            (SELECT COUNT(*) FROM machines
             WHERE status = 'in_repair') AS machines_in_repair,
            (SELECT COUNT(*) FROM sms_messages
             WHERE status = 'failed' AND created_at >= CURRENT_DATE) AS failed_sms_count,
            (SELECT COUNT(*) FROM callbacks
             WHERE status = 'open') AS open_callbacks
        """
    ).fetchone()

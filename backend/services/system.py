from queries import logs as logs_q
from queries import system as system_q

RECENT_ERRORS = 10


def get_status(conn):
    users_by_role = {
        row["role"]: row["total"] for row in system_q.count_active_users_by_role(conn)
    }
    return {
        "db_connected": system_q.ping(conn),
        "users_count": sum(users_by_role.values()),
        "users_by_role": users_by_role,
        **system_q.read_counts(conn),
        "recent_errors": logs_q.list_sms_messages(conn, None, "failed", None, RECENT_ERRORS, 0),
    }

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

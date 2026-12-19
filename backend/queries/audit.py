def insert_audit_log(conn, user_id, module, record_id, action, details):
    conn.execute(
        """
        INSERT INTO audit_logs (user_id, module, record_id, action, details)
        VALUES (%s, %s, %s, %s, %s)
        """,
        (user_id, module, record_id, action, details),
    )

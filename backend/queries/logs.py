SELECT_SMS = """
    SELECT sms_messages.id, sms_messages.direction, sms_messages.phone,
           sms_messages.text, sms_messages.status, sms_messages.error,
           sms_messages.created_at, users.name AS user_name
    FROM sms_messages
    LEFT JOIN users ON users.id = sms_messages.user_id
"""


def list_audit_logs(conn, user_id, module, from_date, to_date, limit, offset):
    conditions = ["TRUE"]
    values = []
    if user_id is not None:
        conditions.append("audit_logs.user_id = %s")
        values.append(user_id)
    if module:
        conditions.append("audit_logs.module = %s")
        values.append(module)
    if from_date:
        conditions.append("audit_logs.created_at >= %s::date")
        values.append(from_date)
    if to_date:
        conditions.append("audit_logs.created_at < %s::date + 1")
        values.append(to_date)
    where = " AND ".join(conditions)
    return conn.execute(
        f"""
        SELECT audit_logs.id, audit_logs.user_id, users.name AS user_name,
               audit_logs.module, audit_logs.record_id, audit_logs.action,
               audit_logs.details, audit_logs.created_at
        FROM audit_logs
        JOIN users ON users.id = audit_logs.user_id
        WHERE {where}
        ORDER BY audit_logs.id DESC
        LIMIT %s OFFSET %s
        """,
        [*values, limit, offset],
    ).fetchall()


def list_sms_messages(conn, direction, status, phone, limit, offset):
    conditions = ["TRUE"]
    values = []
    if direction:
        conditions.append("sms_messages.direction = %s")
        values.append(direction)
    if status:
        conditions.append("sms_messages.status = %s")
        values.append(status)
    if phone:
        conditions.append("sms_messages.phone LIKE %s")
        values.append(f"%{phone}%")
    where = " AND ".join(conditions)
    return conn.execute(
        SELECT_SMS + f" WHERE {where} ORDER BY sms_messages.id DESC LIMIT %s OFFSET %s",
        [*values, limit, offset],
    ).fetchall()

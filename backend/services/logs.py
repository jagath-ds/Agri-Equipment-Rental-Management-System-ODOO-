from queries import logs as logs_q
from schemas.common import clean_phone


def list_audit_logs(conn, user_id, module, from_date, to_date, page, page_size):
    offset = (page - 1) * page_size
    return logs_q.list_audit_logs(conn, user_id, module, from_date, to_date, page_size, offset)


def list_sms_messages(conn, direction, status, phone, page, page_size):
    offset = (page - 1) * page_size
    digits = clean_phone(phone) if phone else None
    return logs_q.list_sms_messages(conn, direction, status, digits, page_size, offset)
